from __future__ import annotations
import argparse, asyncio, json
from pathlib import Path
from .router import EnsembleRouter, OllamaClient

def main() -> int:
    parser = argparse.ArgumentParser(description="Local Ollama model ensemble")
    parser.add_argument("prompt", nargs="?", default="")
    parser.add_argument("--config", default="model-fabric/config.json")
    parser.add_argument("--base-url")
    parser.add_argument("--models", help="Comma-separated Ollama tags")
    parser.add_argument("--judge")
    parser.add_argument("--strategy", choices=["fastest", "synthesize", "compare"], default="synthesize")
    parser.add_argument("--timeout", type=float)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    config_path = Path(args.config)
    config = json.loads(config_path.read_text()) if config_path.exists() else {}
    client = OllamaClient(args.base_url or config.get("base_url", "http://127.0.0.1:11434"),
                          args.timeout or config.get("timeout_seconds", 120))
    async def run() -> int:
        try:
            if args.list:
                print("\n".join(await client.tags()))
                return 0
            if not args.prompt.strip(): parser.error("provide a prompt or use --list")
            models = args.models.split(",") if args.models else config.get("models", ["mistral"])
            router = EnsembleRouter(client, models, args.judge or config.get("judge_model"),
                                    config.get("max_concurrency", 3))
            result = await router.run(args.prompt, args.strategy)
            print(json.dumps(result.to_dict(), indent=2) if args.json else result.answer)
            return 0 if any(x.ok for x in result.results) else 1
        except Exception as exc:
            print(f"ModelFabric error: {exc}")
            return 2
    return asyncio.run(run())

if __name__ == "__main__":
    raise SystemExit(main())
