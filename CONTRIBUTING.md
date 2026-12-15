# Contributing to Echo

Echo is a local desktop assistant. Changes should preserve local-first operation and keep desktop actions narrow and explicit.

## Development checks

```bash
python -m compileall -q backend
cd dashboard
npm ci
npm test -- --watchAll=false
npm run build
```

For Electron changes, use a dedicated test machine/profile and verify the app starts and shuts down cleanly.

## Safety requirements

- Keep speech recognition and Ollama inference local unless a change explicitly documents otherwise.
- Keep desktop actions allowlisted; never execute arbitrary model-generated shell commands.
- Do not log microphone audio, credentials, or personal memory contents.
- Keep tests deterministic and avoid requiring a live microphone or running Ollama service.
- Explain platform-specific behaviour for macOS and Windows.
