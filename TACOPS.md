# TacOps — Decentralized Communications Dashboard

The HTML client for the group-first social layer. No EXE, no packaging step: the
browser build is the source of truth and the future desktop shell will load these
same files.

## Run

```
python server.py
```

Open `http://127.0.0.1:8898/tacops`.

The existing Commons client remains at `/`; the relay remains optional at `:8899`.

## What the screen does

- **Reddit-shaped feed** — groups in the left rail, posts in the centre, cover
  identity and vault in the right rail.
- **Group mode (default)** — posts are sealed with the group key before they enter
  the signed log. The platform pages are untouched.
- **Native mode** — opens the platform's own composer or share surface. You press
  send there. TacOps never posts to a page for you.
- **Cover identity** — links a local label per platform. The packaged build opens
  the provider OAuth window; the HTML build stores the label only and never asks
  for a password.
- **Group vault** — the group key is sealed at rest by an OS-protected master key
  (DPAPI/0600) and wrapped to each member with X25519, a four-layer HKDF schedule,
  and AES-256-GCM. Epoch rotation is manual and on leave.
- **P2P (beta)** — room-code WebRTC; each session derives its own quad-layer HKDF key. Manual: `P2P-MANUAL.md`.

## Platforms

Facebook, X, Google, Reddit, YouTube, Instagram, LinkedIn, TikTok.

Native share intents are wired for X, Facebook, Reddit, and LinkedIn. Inline playback is limited to TikTok, YouTube, and Google Drive. Google is a search surface. Publishing still follows each platform's app review and API rules. Real page publishing requires each platform's app review and
OAuth credentials on the server:

```
FACEBOOK_CLIENT_ID / FACEBOOK_CLIENT_SECRET
X_CLIENT_ID / X_CLIENT_SECRET
GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET
REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET
INSTAGRAM_CLIENT_ID / INSTAGRAM_CLIENT_SECRET
LINKEDIN_CLIENT_ID / LINKEDIN_CLIENT_SECRET
TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET
```

`GET /api/platforms` reports which sets are present. The OAuth callback/token
exchange is deliberately not wired into the HTML build; it belongs in the
packaged app.

## API

```
GET  /api/state
GET  /api/platforms
GET  /api/vault/status?group=g1_…
GET  /api/groups/:id
POST /api/identity                 {handle}
POST /api/groups                   {handle, name}
POST /api/groups/:id/post          {handle, text}      # encrypted when vault ready
POST /api/groups/:id/join          {handle, invite?, exp?}
POST /api/groups/:id/invite        {handle, invitee, ttl}
POST /api/groups/:id/relay/sync    {}
```

## Files

```
client/tacops.html   shell
client/tacops.css    black liquid-glass + Reddit layout
client/tacops.js     state, feed, composer, native modal, vault panel
commons/vault.py     X25519 / HKDF ×4 / AES-256-GCM group vault
tests/test_vault.py  key wrap, wrong-member rejection, seal/AAD tests
```

## Limits

- Local-first prototype: group keys and private keys live in `data/`.
- No media upload, no threads pane yet, no mobile layout below 620px beyond the
  stacked rails.
- Native publishing is subject to each platform's API approval and rules.
- OAuth token exchange is the next packaging task; this page is the interface.
