# TacOps — Technical Operations

A local-first, group-owned social dashboard. Created by the Architect (Oroboros Labs). It looks and works like a charcoal
Reddit feed, but posts are sealed into encrypted groups unless the user chooses
to open a platform's own native composer.

No accounts, no telemetry, no hosted service. The server binds to `127.0.0.1` by
default. The relay is optional and separate.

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
