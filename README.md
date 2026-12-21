# Echo

[![CI](https://github.com/damnsunnyy/Echo/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/damnsunnyy/Echo/actions/workflows/ci.yml) [![Stars](https://img.shields.io/github/stars/damnsunnyy/Echo?style=flat-square)](https://github.com/damnsunnyy/Echo/stargazers) [![Issues](https://img.shields.io/github/issues/damnsunnyy/Echo?style=flat-square)](https://github.com/damnsunnyy/Echo/issues) [![Last commit](https://img.shields.io/github/last-commit/damnsunnyy/Echo?style=flat-square)](https://github.com/damnsunnyy/Echo/commits/main)

![Echo CI](https://github.com/damnsunnyy/Echo/actions/workflows/ci.yml/badge.svg?branch=main)

Echo is a local-first desktop voice assistant prototype. It combines wake-word listening, speech transcription, an Ollama-powered response/action loop, simple remembered preferences, and a live React dashboard for assistant events.

## Current capabilities

- Voice capture and transcription with Faster Whisper
- Local language-model responses through Ollama (`mistral` by default)
- Small allowlisted desktop actions: open an app and search the web
- Local preference and fact memory, stored in `memory.json` at runtime
- FastAPI log endpoints and a WebSocket event feed for the dashboard
- Electron desktop window for the dashboard

The dashboard shows whether the local event service is connected, reconnects after a disconnect, and keeps the latest 100 events in the current browser session. It does not store the session feed.

## Dashboard preview

![Echo dashboard showing its standby state and offline local service status](dashboard/public/preview.jpg)

## Local setup

Echo needs a microphone, speakers, Node.js, Python, and a local Ollama installation. The voice model is downloaded by Faster Whisper on first use; Ollama models are managed separately by Ollama.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull mistral
```

Install the dashboard and desktop dependencies once:

```bash
cd dashboard && npm install
cd ../app && npm install
```

Start the services in separate terminals from the repository root:

```bash
ollama serve
```

```bash
source .venv/bin/activate
uvicorn backend.api.server:app --reload
```

```bash
source .venv/bin/activate
python -m backend.voice.listen
```

```bash
cd dashboard && npm start
```

The Electron shell can be started with `cd app && npm start` after the services and dashboard are running.

## Quality checks

Run the same checks used by GitHub Actions before opening a pull request:

```bash
python -m compileall -q backend
cd dashboard && CI=true npm test -- --watchAll=false && npm run build
cd ../app && node --check main.js
```

The CI workflow checks backend Python syntax, dashboard tests and production compilation, and Electron entry-point syntax. It deliberately avoids downloading local speech models or requiring a microphone in CI.

## Privacy and safety

Speech recognition and the Ollama model run locally. The assistant can open apps and web searches based on model output, so review actions before using this prototype around sensitive work. Its memory file may contain personal facts or preferences; it is intentionally excluded from version control. Do not commit logs, recordings, local model files, or environment directories.

The current prototype is configured for macOS and Windows speech output. It is not a continuously available hosted service; its microphone and local model dependencies require a desktop machine.

## Project structure

See [CONTRIBUTING.md](CONTRIBUTING.md) for development checks and [SECURITY.md](SECURITY.md) for responsible vulnerability reporting.



```text
backend/       FastAPI, voice loop, local model, memory, and actions
dashboard/     React live-event dashboard
app/           Electron desktop shell
```

## ModelFabric — local multi-model ensemble

This repository also includes **ModelFabric**, a self-contained Python subproject for orchestrating multiple local Ollama models. It supports parallel fan-out, fastest-response selection, side-by-side comparison, and optional judge-model synthesis. It uses only the Python standard library and local Ollama HTTP API.

See [ModelFabric setup and architecture](model-fabric/README.md). Run it from the repository root with `python -m model_fabric --list`, then `python -m model_fabric "your prompt" --models mistral,llama3.2 --strategy synthesize --judge mistral`.

ModelFabric performs inference-time orchestration, not model-weight merging. Parallel calls can increase answer breadth but compete for local compute resources; use the `fastest` strategy for minimum time-to-first-response.
