# Contributing to Echo

Thanks for helping improve Echo.

## Local checks

- Python syntax: `python -m compileall -q backend`
- Dashboard tests: `cd dashboard && CI=true npm test -- --watchAll=false`
- Dashboard production build: `cd dashboard && npm run build`
- Electron shell syntax: `node --check app/main.js`

## Development boundaries

- Keep microphone capture and local inference opt-in and clearly visible.
- Do not add network transmission of audio, transcripts, or memory without explicit user-facing disclosure and consent.
- Keep desktop actions allowlisted; do not turn model output into unrestricted shell execution.
- Never commit `memory.json`, recordings, logs, model weights, API credentials, or local environment directories.
- Add tests for dashboard state and event-feed behaviour when changing UI logic.

## Pull requests

Describe the user-visible change, the affected component, how it was tested, and any platform-specific requirements. Include screenshots for dashboard UI changes when useful.
