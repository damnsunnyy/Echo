"""Async fan-out/fan-in orchestration for local Ollama chat models."""
from __future__ import annotations
import asyncio, json, time, urllib.request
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
        return {"strategy": self.strategy, "answer": self.answer,
                "total_latency_ms": self.total_latency_ms, "judge_model": self.judge_model,
                "models": [asdict(x) | {"ok": x.ok} for x in self.results]}

class OllamaClient:
    def __init__(self, base_url: str = "http://127.0.0.1:11434", timeout: float = 120):
        self.base_url, self.timeout = base_url.rstrip("/"), timeout
    def _request(self, path: str, payload: dict | None = None) -> dict:
        data = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request(self.base_url + path, data=data,
            headers={"Content-Type": "application/json"} if data else {},
            method="POST" if data else "GET")
        with urllib.request.urlopen(req, timeout=self.timeout) as response:
            return json.loads(response.read().decode())
    async def tags(self) -> list[str]:
        data = await asyncio.to_thread(self._request, "/api/tags")
        return [m["name"] for m in data.get("models", []) if m.get("name")]
    async def chat(self, model: str, prompt: str) -> str:
        data = await asyncio.to_thread(self._request, "/api/chat", {
            "model": model, "messages": [{"role": "user", "content": prompt}], "stream": False})
        return str(data.get("message", {}).get("content", "")).strip()

class EnsembleRouter:
    def __init__(self, client: OllamaClient, models: list[str],
                 judge_model: str | None = None, max_concurrency: int = 3):
        if not models: raise ValueError("At least one model is required")
        self.client, self.models, self.judge_model = client, list(dict.fromkeys(models)), judge_model
        self.semaphore = asyncio.Semaphore(max(1, max_concurrency))
    async def _run_one(self, model: str, prompt: str) -> ModelResult:
        start = time.perf_counter()
        try:
            async with self.semaphore:
                response = await asyncio.wait_for(self.client.chat(model, prompt), self.client.timeout)
            if not response: raise RuntimeError("Model returned an empty response")
            return ModelResult(model, response, round((time.perf_counter()-start)*1000))
        except Exception as exc:
            return ModelResult(model, latency_ms=round((time.perf_counter()-start)*1000),
                               error=f"{type(exc).__name__}: {exc}")
    async def run(self, prompt: str, strategy: str = "synthesize") -> RunResult:
        if not prompt.strip(): raise ValueError("Prompt cannot be empty")
        if strategy not in {"fastest", "synthesize", "compare"}:
            raise ValueError("Strategy must be fastest, synthesize, or compare")
        start = time.perf_counter()
        tasks = [asyncio.create_task(self._run_one(m, prompt)) for m in self.models]
        if strategy == "fastest":
            pending, results = set(tasks), []
            while pending:
                done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                results.extend(t.result() for t in done)
                winner = next((x for x in results if x.ok), None)
                if winner:
                    for task in pending: task.cancel()
                    await asyncio.gather(*pending, return_exceptions=True)
                    return RunResult(strategy, winner.response, results,
                                     round((time.perf_counter()-start)*1000))
            return RunResult(strategy, "", results, round((time.perf_counter()-start)*1000))
        results = await asyncio.gather(*tasks)
        good = [x for x in results if x.ok]
        answer, judge_name = "", None
        if not good:
            answer = "No model returned a successful response. Check Ollama, model tags, and available memory."
        elif strategy == "compare":
            answer = ""
        elif self.judge_model:
            evidence = "\n\n".join(f"[{x.model} | {x.latency_ms} ms]\n{x.response}" for x in good)
            prompt_for_judge = ("Synthesize these responses accurately. Merge agreement, preserve meaningful "
                "disagreement, remove repetition, and do not invent facts.\n\nQUESTION:\n" + prompt +
                "\n\nRESPONSES:\n" + evidence)
            judge = await self._run_one(self.judge_model, prompt_for_judge)
            judge_name = self.judge_model
            if judge.ok: answer = judge.response
            else:
                results.append(judge)
                answer = self._fallback(good)
        else:
            answer = self._fallback(good)
        return RunResult(strategy, answer, results,
                         round((time.perf_counter()-start)*1000), judge_name)
    @staticmethod
    def _fallback(results: list[ModelResult]) -> str:
        return "\n\n".join(f"### {x.model}\n{x.response}" for x in results)
