# Security

TacOps is local-first. The server binds to `127.0.0.1` by default; do not expose it
to a network without TLS, authentication, and rate limiting.

## Reporting

Report security issues privately to the repository maintainers. Do not open a
public issue containing an exploit, key, token, or private group data.

## Current model

- Ed25519 identities and signed group events.
- X25519 group-key exchange with a four-layer HKDF schedule and AES-256-GCM.
- Group keys are sealed at rest with an OS-protected master key (DPAPI on Windows,
  0600 file on Linux) and wrapped to members with X25519/HKDF×4/AES-GCM.
- The server decrypts the group key at runtime for the local app. This is not
  absolute end-to-end encryption; a compromised user session can reach the keys.
- Key rotation is available manually and on leave; old epochs remain for history.
- P2P chat uses ECDH P-256 and its own quad-layer HKDF schedule; SDP signaling
  goes through the local server, messages do not.
- OAuth token exchange and API publishing are not implemented in the HTML build.
- Platform embeds (TikTok, YouTube, Google Drive) load from the provider and may
  contact that provider directly.

## Before public hosting

Add TLS, authentication, per-user authorization, key isolation, rate limiting,
backups, audit logging, moderation, and a privacy/DMCA process. Do not publish the
current `127.0.0.1` server directly.
