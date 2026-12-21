# ModelFabric

**A local-first ensemble router for Ollama models.** Run several local models in parallel, compare their outputs, and optionally synthesize a single answer with a judge model. No API keys, hosted inference, telemetry, or paid services.

> This is an ensemble, not model-weight merging. Models remain separate processes. Parallel inference can improve coverage or reduce time-to-first-answer, but it does not make each model's tokens compute faster. Synthesis waits for selected responses and adds another inference pass. Use `fastest` when latency matters most.

## Requirements

- Python 3.11+
- [Ollama](https://ollama.com/) running locally
- At least two models pulled locally for ensemble mode (for example `ollama pull mistral` and `ollama pull llama3.2`)

No Python dependencies are required.

## Quick start

```bash
ollama serve
ollama pull mistral
ollama pull llama3.2
python -m model_fabric --list
python -m model_fabric "Explain database indexing" --models mistral,llama3.2 --strategy synthesize --judge mistral
```

Run the tests:

```bash
python -m unittest discover -s model_fabric/tests -v
```

## Strategies

| Strategy | Behaviour | Best for |
|---|---|---|
| `fastest` | Returns the first successful model response and cancels pending calls | Lowest time-to-first-answer |
| `synthesize` | Fans out to all selected models, then asks a judge model to merge useful non-duplicate insights | Broad, consolidated answers |
| `compare` | Returns every model response with latency and errors; no extra judge pass | Inspection and evaluation |

The router records per-model latency, success, and response length. A failed or unavailable model does not invalidate successful peers. Requests have a timeout and a bounded concurrency limit.

## Configuration

Copy `config.example.json` to `config.json` and edit model names, base URL, timeout, and concurrency. Model names must match tags returned by `ollama list`.

```json
{
  "base_url": "http://127.0.0.1:11434",
  "timeout_seconds": 120,
  "max_concurrency": 4,
  "models": ["mistral", "llama3.2", "qwen2.5:7b"],
  "judge_model": "mistral"
}
```

`config.json` is local configuration and should not contain secrets. It is git-ignored.

## Design

1. **Discover** locally installed Ollama model tags.
2. **Fan out** one prompt to selected models concurrently.
3. **Isolate failures** so a model timeout or missing tag does not stop peers.
4. **Select or synthesize** according to the requested strategy.
5. **Return provenance**: model names, timings, failures, and final output.

The synthesizer is instructed to reconcile agreement, preserve useful disagreement, and avoid inventing facts. It is still an LLM output and should be reviewed for high-stakes use.

## Resource planning

Parallel models compete for RAM/VRAM and may slow each other down or cause Ollama to queue requests. Start with two small quantized models. Set `max_concurrency` to the number your machine can sustain. Use `fastest` if memory pressure or latency is more important than answer breadth.

## Scope and roadmap

This first release is a dependency-free Python CLI/core. A future UI can be built on the same stable `EnsembleRouter` interface. No cloud routing, model downloads, or hidden background processes are performed.
