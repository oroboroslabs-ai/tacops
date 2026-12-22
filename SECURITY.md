# Security

TacOps is local-first. The server binds to `127.0.0.1` by default; do not expose it
to a network without TLS, authentication, and rate limiting.

## Reporting

Report security issues privately to the repository maintainers. Do not open a
public issue containing an exploit, key, token, or private group data.

## Current model

- Ed25519 identities and signed group events.
- X25519 group-key exchange with a four-layer HKDF schedule and AES-256-GCM.
- Group keys and private keys are stored in the local data folder. The server
  holds the group key on this prototype so it can wrap it for new members.
- OAuth token exchange and API publishing are not implemented in the HTML build.
- Platform embeds (TikTok, YouTube, Google Drive) load from the provider and may
  contact that provider directly.

## Before public hosting

Add TLS, authentication, per-user authorization, key isolation, rate limiting,
backups, audit logging, moderation, and a privacy/DMCA process. Do not publish the
current `127.0.0.1` server directly.
