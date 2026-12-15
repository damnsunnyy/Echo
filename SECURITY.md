# Security policy

## Reporting

Please report security vulnerabilities privately to **shubham.meghani.work@gmail.com**. Include the affected component, reproduction steps, impact, and a proposed mitigation where possible. Remove secrets, recordings, transcripts, and personal data from reports.

## Data handling

Echo is designed around local speech processing and local model inference. Do not commit microphone recordings, transcripts, memory files, browser sessions, local model files, logs, or credentials.

## Desktop actions

The assistant's action layer must remain allowlisted. Never pass untrusted model output directly to a shell, terminal, or arbitrary executable. Require clear user confirmation before introducing actions with external or destructive effects.
