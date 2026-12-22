# TacOps Manual

## 1. What TacOps is

TacOps is a local-first, group-owned communications dashboard. It looks and
works like a charcoal Reddit feed, but the unit is an encrypted group rather than
a platform page. A local post stays in the group; a native post opens the
platform's own composer only when the user chooses it.

The app runs on the user's machine. There is no hosted TacOps tenant and no
telemetry. The server binds to `127.0.0.1` by default.

## 2. Principles

- **Local-first.** Groups, identities, keys, and posts live on the local machine.
- **Group-owned.** The group key is wrapped to its members; posts are sealed
  before entering the signed log.
- **No silent posting.** Local and native are separate modes.
- **No credential collection.** OAuth, where added, uses the provider window;
  TacOps never asks for a platform password.
- **Truthful surfaces.** A provider that refuses embedding is shown as a link,
  not faked as a player.

## 3. Requirements

- Python 3.11+ (3.12 or 3.14 tested)
- `cryptography` from `requirements.txt`
- A modern browser
- Optional: Docker Desktop for the container path
- Optional: PyInstaller for local binaries

## 4. Run from source

```bash
python -m pip install -r requirements.txt
python server.py
```

Open <http://127.0.0.1:8898/tacops>.

The Commons client is still at `/`; the optional relay is a separate process:

```bash
python relay.py
```

## 5. Docker

```bash
docker compose up --build
```

Open <http://127.0.0.1:8898/tacops>. The compose file binds only to
`127.0.0.1` and mounts `./data` into the container.

## 6. Windows portable build

```powershell
python -m pip install -r requirements.txt -r requirements-build.txt
.\packaging\windows\build.ps1
```

Outputs:

```
dist/TacOps/TacOps.exe
dist/TacOps-windows-x64.zip
dist/SHA256SUMS.txt
```

`TacOps.exe` starts the local server and opens the dashboard. Data lives in
`%LOCALAPPDATA%\TacOps`. The build is unsigned unless a signing certificate is
supplied.

## 7. Linux

Source run:

```bash
./run.sh
```

Build a PyInstaller bundle on Linux:

```bash
python3 -m pip install -r requirements.txt -r requirements-build.txt
./packaging/linux/build.sh
```

Output: `dist/TacOps-linux-x64.tar.gz`.

## 8. First run

1. Open the dashboard.
2. Click **Create identity** and choose a handle.
3. The app creates an Ed25519 signing identity and an X25519 vault key locally.
4. There is no password and no account server.

Identity data is stored under the local data folder:

- Windows: `%LOCALAPPDATA%\TacOps\identities`
- Linux: `~/.local/share/tacops/identities`
- Source: `./data/identities`

## 9. Groups

### Create

Click **+ create** in **Decentralized groups**. The name is prefilled; edit it
and press Enter or **Create & show key**. TacOps creates the signed group and
the vault, then opens **Group access**.

### Join

Click **Join a group**. Search by name or group ID and select a group. Open
groups open directly; keys are handled by the app. New groups are open by
default, so there is no missing invite/expiry gap.

### Access sheet

**Group access / key** shows:

- group name and ID
- join link
- vault fingerprint
- join policy
- copy-link and copy-ID buttons

The sheet exists for edge cases. Normal joins do not ask users to type keys.

### Remove

**Remove group** sits directly under **Join a group**. It deletes the local group
folder and vault after confirmation. Copies already sent to a relay are not
deleted.

## 10. Local posting

**Local · encrypted** is the default composer mode.

- The post keeps the Reddit-style card look.
- The text is sealed with the group key.
- Platform chips mark the post (`for X`, `for TikTok`, etc.) without posting to
  the platform.
- The signed event carries the platform marks as metadata.

The group key is protected in three layers:

1. **OS keystore** — DPAPI on Windows (user-bound) or a `0600` master-key file on Linux.
2. **Vault at rest** — the group key is sealed with the master key in `vault.json`; no plaintext group key is stored.
3. **Member wrap** — X25519 ephemeral exchange + four-layer HKDF-SHA256 + AES-256-GCM wraps the group key to each member.

The server must decrypt the key at runtime to serve the local app. This protects
against disk theft and relay readers, not a compromised user session.

**Rotation:** the vault carries an epoch. Use **Rotate group key** or leave a group;
the next key is wrapped only to current members. Old epochs are retained for
history; a removed member can still read old posts they already had, but not
future posts.

## 11. Native posting and OAuth

**Native** opens the platform's own composer/share surface. TacOps never posts
to a page for you.

The HTML build stores a local cover label for connectors. OAuth token exchange
and API publishing are **not wired** in this build. Real API posting requires a
developer app per platform, scopes, a callback, and token storage. See
`TACOPS.md`.

## 12. Video

Inline playback is limited to:

- TikTok (`tiktok.com/.../video/...`)
- YouTube (watch, Shorts, live, `youtu.be`)
- Google Drive (`drive.google.com/file/d/...`)

All play from their provider; nothing is rehosted. Owner-disabled, private,
age-restricted, or removed YouTube videos cannot be forced to play by any client;
the card offers **Open on YouTube**.

The **Shorts** filter shows TikTok and YouTube Shorts.

## 13. P2P

`/p2p` is a room-code WebRTC chat, currently **beta**. See `P2P-MANUAL.md`. The host creates a 6-character room, the guest
joins the code, and the server only relays SDP; messages never touch the server.

Each session generates an ECDH P-256 keypair, exchanges public keys over the data
channel, and derives its own **quad-layer HKDF-SHA256 session hypercube**. Messages
are AES-256-GCM with a per-message nonce and room/sequence AAD. The UI shows a
safety code.

Default ICE uses LAN host candidates plus public STUN. Add a TURN relay in the
optional panel for strict NATs; there is no bundled TURN server. Headless/browser
ICE can fail when UDP/firewall is blocked.

## 14. Data and backup

Back up the data folder:

- Windows: `%LOCALAPPDATA%\TacOps`
- Linux: `~/.local/share/tacops`
- Source/Docker: `./data`

The data folder includes identities, group folders, vault files, logs, and solo
notes. Treat it as secret material. Do not commit it.

## 15. Security

Read `SECURITY.md`. The current server is local-only. Before exposing it:

- TLS and authentication
- per-user authorization
- key isolation / client-side keys
- rate limiting
- backups and audit logs
- moderation and abuse process
- privacy/DMCA process

## 16. Build and test

```bash
python -m pytest -q tests
node --check client/tacops.js
```

The current suite covers the core and vault; the server is local and should gain
API tests before public hosting.

## 17. Release and signing

Follow `PUBLISH.md`. A release is not “trusted” just because it has a hash.

1. Build cleanly with locked dependencies.
2. Authenticode-sign the EXE, helpers, and installer; timestamp them.
3. SHA-256 the artifacts; sign `SHA256SUMS.txt`.
4. Submit to VirusTotal and Microsoft Security Intelligence.
5. Publish scan links and signature-verification output.
6. Use EV/Azure Trusted Signing/SignPath for SmartScreen reputation.

Unsigned local builds will warn. Do not label them trusted.

## 18. Troubleshooting

**Port in use** — set `TACOPS_PORT` or let the launcher choose the next free port.

**Commander offline** — the optional draft endpoint needs the local Ollama model;
the rest of the app works without it.

**Video unavailable** — the provider blocked embedding or the video is private,
age-restricted, or removed. Use **Open on …**.

**Group key missing** — the vault initializes on the first new post for legacy
groups. Refresh the group after posting.

**Page looks like raw HTML** — the CSS/JS did not load; verify `/tacops.css` and
`/tacops.js` return 200 and hard-refresh.

## 19. Limits and roadmap

- OAuth token exchange and API publishing.
- Threaded comments and notifications.
- Media upload without rehosting.
- Better key isolation for hosted use.
- Signed Windows/Linux releases.
- More connectors, accessibility, and localization.

## 20. Licence and credit

AGPL-3.0. Contributions are welcome under `CLA.md` and `GOVERNANCE.md`; keep the
app true to its local-first form and credit the creator/Architect. The name and
marks are reserved under `TRADEMARK.md`.
