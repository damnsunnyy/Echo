"""Async fan-out / fan-in orchestration for local Ollama chat models."""
from __future__ import annotations

import asyncio
import json
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class ModelResult:
    model: str
    response: str = ""
    latency_ms: int = 0
    error: str | None = None

    @property
    def ok(self) -> bool:
        return bool(self.response) and self.error is None


@dataclass
class RunResult:
    strategy: str
    answer: str
    results: list[ModelResult]
    total_latency_ms: int
    judge_model: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy,
            "answer": self.answer,
            "total_latency_ms": self.total_latency_ms,
            "judge_model": self.judge_model,
            "models": [asdict(item) | {"ok": item.ok} for item in self.results],
        }


class OllamaClient:
    def __init__(self, base_url: str, timeout: float = 120):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}{path}", data=body,
            headers={"Content-Type": "application/json"}, method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            return json.loads(response.read().decode("utf-8"))

    def _get(self, path: str) -> dict[str, Any]:
        request = urllib.request.Request(f"{self.base_url}{path}")
        with urllib.request.urlopen(request, timeout=min(self.timeout, 10)) as response:
            return json.loads(response.read().decode("utf-8"))

    async def tags(self) -> list[str]:
        data = await asyncio.to_thread(self._get, "/api/tags")
        return [item.get("name", "") for item in data.get("models", []) if item.get("name")]

    async def chat(self, model: str, prompt: str) -> str:
        data = await asyncio.to_thread(
            self._post, "/api/chat",
            {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False},
        )
        return str(data.get("message", {}).get("content", "")).strip()


class EnsembleRouter:
    def __init__(
        self, client: OllamaClient, models: list[str],
        judge_model: str | None = None, max_concurrency: int = 3,
    ):
        if not models:
            raise ValueError("At least one model is required")
        self.client = client
        self.models = list(dict.fromkeys(models))
        self.judge_model = judge_model
        self.semaphore = asyncio.Semaphore(max(1, max_concurrency))

    async def _run_one(self, model: str, prompt: str) -> ModelResult:
        started = time.perf_counter()
        try:
            async with self.semaphore:
                response = await asyncio.wait_for(
                    self.client.chat(model, prompt), timeout=self.client.timeout
                )
            if not response:
                raise RuntimeError("Model returned an empty response")
            return ModelResult(model, response, round((time.perf_counter() - started) * 1000))
        except Exception as exc:
            return ModelResult(
                model, latency_ms=round((time.perf_counter() - started) * 1000),
                error=f"{type(exc).__name__}: {exc}",
            )

    async def run(self, prompt: str, strategy: str = "synthesize") -> RunResult:
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty")
        if strategy not in {"fastest", "synthesize", "compare"}:
            raise ValueError("Strategy must be fastest, synthesize, or compare")

        started = time.perf_counter()
        tasks = [asyncio.create_task(self._run_one(model, prompt)) for model in self.models]

        if strategy == "fastest":
            results: list[ModelResult] = []
            pending = set(tasks)
            while pending:
                done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                results.extend(task.result() for task in done)
                winner = next((item for item in results if item.ok), None)
                if winner:
                    for task in pending:
                        task.cancel()
                    await asyncio.gather(*pending, return_exceptions=True)
                    return RunResult(strategy, winner.response, results,
                                     round((time.perf_counter() - started) * 1000))
            return RunResult(strategy, "", results, round((time.perf_counter() - started) * 1000))

        results = await asyncio.gather(*tasks)
        successful = [item for item in results if item.ok]
        if not successful:
            answer = "No model returned a successful response. Check Ollama, model tags, and available memory."
        elif strategy == "compare":
            answer = ""
        elif not self.judge_model:
            answer = self._fallback_merge(successful)
        else:
            evidence = "\n\n".join(
                f"[{item.model} | {item.latency_ms} ms]\n{item.response}" for item in successful
            )
            judge_prompt = (
                "Synthesize the model responses into one accurate, useful answer. "
                "Merge consistent insights, preserve meaningful disagreements, remove repetition, "
                "and explicitly say when the responses conflict. Do not invent details.\n\n"
                f"USER QUESTION:\n{prompt}\n\nMODEL RESPONSES:\n{evidence}"
            )
            judge = await self._run_one(self.judge_model, judge_prompt)
            if judge.ok:
                answer = judge.response
            else:
                results.append(judge)
                answer = self._fallback_merge(successful)
        return RunResult(strategy, answer, results,
                         round((time.perf_counter() - started) * 1000),
                         self.judge_model if strategy == "synthesize" and self.judge_model else None)

    @staticmethod
    def _fallback_merge(results: list[ModelResult]) -> str:
        return "\n\n".join(f"### {item.model}\n{item.response}" for item in results)
