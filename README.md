# TacOps — Technical Operations

**Local-first, group-owned social dashboard. Encrypted groups, zero telemetry, runs on 127.0.0.1.**

[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-2.1.0--beta.1-black.svg)](CHANGELOG.md)
[![Platforms](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20Docker-lightgrey.svg)](#quick-start)

TacOps is a charcoal Reddit-style dashboard where the group owns its posts, its keys and its feed.
No accounts, no hosted service, no telemetry. The server binds to `127.0.0.1`; posts are sealed with
X25519-wrapped group keys and AES-256-GCM; P2P chat runs over WebRTC with a four-layer HKDF session key.

- Product page: <https://oroboroslabs-ai.github.io/anthropic/tacops.html>
- Release notes: <https://oroboroslabs-ai.github.io/anthropic/tacops-updates.html>
- Protocol specification: <https://oroboroslabs-ai.github.io/anthropic/core/protocol.html>
## Screenshots

<p align="center">
  <img src="docs/screens/tacops-dashboard-commons.png" alt="TacOps dashboard with a signed group feed" width="820">
</p>

<p align="center">
  <img src="docs/screens/tacops-composer-vault.png" alt="Composer, cover identity and group vault" width="400">
  <img src="docs/screens/tacops-dashboard-video.png" alt="Vault-encrypted post with inline video" width="400">
</p>

**Static demo, no server:** <https://oroboroslabs-ai.github.io/anthropic/tacops-demo/> — the real client with
a per-browser data shim. Nothing leaves your machine.
## Quick start

Docker (fastest):

```bash
docker compose up --build
```

Then open <http://127.0.0.1:8898/tacops>. Data stays in `./data`.

Windows portable: download the release ZIP, run `TacOps.exe`, and the dashboard opens.

## Run from source

```bash
python -m pip install -r requirements.txt
python server.py
```

Open <http://127.0.0.1:8898/tacops>.

The existing Commons client remains at `/`. TacOps is the release focus.

## Docker

```bash
docker compose up --build
```

Open <http://127.0.0.1:8898/tacops>. Data is stored in `./data`.

## Windows portable build

```powershell
python -m pip install -r requirements.txt -r requirements-build.txt
.\packaging\windows\build.ps1
```

Outputs `dist/TacOps/TacOps.exe`, `dist/TacOps-windows-x64.zip`, and `dist/SHA256SUMS.txt`.
The EXE starts the local server and opens the dashboard.

## Linux

Source run:

```bash
./run.sh
```

Build a portable tarball on Linux (or via the release workflow):

```bash
python3 -m pip install -r requirements.txt -r requirements-build.txt
./packaging/linux/build.sh
```

Outputs `dist/TacOps-linux-x64.tar.gz` and `dist/SHA256SUMS.txt`.

## What works

- Charcoal Reddit-style dashboard; **REDDIT / GLASS** skin toggle.
- Decentralized groups: create, search/join, remove, automatic vault keys.
- Local encrypted posts with X25519/HKDF×4/AES-256-GCM group keys.
- Platform marks for local posts; optional native composer.
- Inline native players for **TikTok, YouTube, and Google Drive**.
- **P2P (beta)** room-code WebRTC chat with a session-local quad-layer HKDF key.
- **Key rotation** manually and on leave; group keys sealed at rest.
- Shorts filter for TikTok and YouTube Shorts.

Other platforms remain account/marking connectors only; they do not embed video.
OAuth token exchange and API publishing are intentionally not wired in this
HTML build. See `TACOPS.md`.

## Security posture

- The server binds to `127.0.0.1` only; there is no hosted tenant and no telemetry.
- Group keys are wrapped per member with X25519; local posts are sealed with AES-256-GCM.
- **Known limit:** the prototype keeps wrapped group keys in the local vault so it can wrap for a
  new member. That makes the local server a decryption authority on this machine. Client-side
  wrapping is the next security milestone; the open items are listed on the release notes page.
- The P2P relay, if used, carries ciphertext only; TURN still sees IP pairs and timing.

## Release and signing

See `PUBLISH.md` and `SECURITY.md`. A published binary should be Authenticode
signed, timestamped, SHA-256 hashed, and scanned before it is offered as trusted.
Unsigned local builds will trigger SmartScreen.

## Product page and manual

- Product page: https://oroboroslabs-ai.github.io/anthropic/tacops.html
- Full manual: `MANUAL.md`
- Governance: `GOVERNANCE.md` · Contributions: `CONTRIBUTING.md` · CLA: `CLA.md`

## License

AGPL-3.0-only. See `LICENSE`, `NOTICE`, and `LICENSING.md`. Commercial or
closed-source use requires AGPL compliance or a separate written licence.
The name and marks are reserved under `TRADEMARK.md`.

## Commercial licensing

The client source is AGPL-3.0-only. Organisations that cannot accept AGPL obligations can obtain a
written commercial licence from the project owner; the name, marks and official builds are
reserved under `TRADEMARK.md`. Contributions are accepted under `CLA.md`, which allows the project
to keep dual licensing coherent.

## Repository layout

```
client/                 static client (TacOps, Commons, P2P)
commons/                core, store, vault
server.py               local HTTP API
tacops_app.py           desktop launcher used by the EXE
packaging/              Windows/Linux build scripts
docs/                   GitHub Pages landing page
tests/                  core and vault tests
```
