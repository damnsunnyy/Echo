from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from .router import EnsembleRouter, OllamaClient


def load_config(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


async def execute(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    base_url = args.base_url or config.get("base_url", "http://127.0.0.1:11434")
    client = OllamaClient(base_url, args.timeout or config.get("timeout_seconds", 120))
    if args.list:
        try:
            for tag in await client.tags():
                print(tag)
            return 0
        except Exception as exc:
            print(f"Cannot reach Ollama at {base_url}: {exc}")
            return 2

    models = args.models.split(",") if args.models else config.get("models", ["mistral"])
    judge = args.judge or config.get("judge_model")
    router = EnsembleRouter(client, models, judge, config.get("max_concurrency", 3))
    try:
        result = await router.run(args.prompt, args.strategy)
    except Exception as exc:
        print(f"Run failed: {exc}")
        return 2
    payload = result.to_dict()
    print(json.dumps(payload, indent=2, ensure_ascii=False) if args.json else result.answer)
    if not any(item.ok for item in result.results):
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run local Ollama models as an ensemble.")
    parser.add_argument("prompt", nargs="?", default="")
    parser.add_argument("--config", default="config.json")
    parser.add_argument("--base-url")
    parser.add_argument("--models", help="Comma-separated Ollama model tags")
    parser.add_argument("--judge", help="Model used to synthesize ensemble responses")
    parser.add_argument("--strategy", choices=["fastest", "synthesize", "compare"], default="synthesize")
    parser.add_argument("--timeout", type=float)
    parser.add_argument("--list", action="store_true", help="List locally installed Ollama models")
    parser.add_argument("--json", action="store_true", help="Print structured JSON output")
    args = parser.parse_args()
    if not args.list and not args.prompt.strip():
        parser.error("provide a prompt or use --list")
    return asyncio.run(execute(args))


if __name__ == "__main__":
    raise SystemExit(main())
