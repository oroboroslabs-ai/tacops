# Commons

A group-decentralized social platform with a liquid-glass client. No accounts, no ads, no corporate
server, no telemetry. A group is a **signed, portable bundle** — policy + membership + append-only log —
that any client can render and any relay can carry. The group owns its rules; the fork is the appeals
court.

## What it does
- **Groups** — signed, hash-chained, client-enforced policy (open/invite, banned terms, length).
- **Chat** — the group feed is the chat: bubbles, live refresh, signed messages.
- **Wire** — pull any RSS/Atom feed through your own server, read headlines, roll them into a group as
  posts. No aggregator, no tracking; private/loopback feed addresses are blocked (SSRF guard).
- **My Solo** — a private, locally signed journal. Never published to a group or relay.
- **Spadial** — a spatial map of the commons: groups orbit the centre, members sit around their group,
  forks link back to their origin. Click a node to enter.
- **P2P** — browser-to-browser chat and voice with **no relay and no signaling server**: exchange one
  code each way (manual offer/answer), chat over a WebRTC data channel, voice with a spatial pan
  control. LAN-first; add a STUN server in `p2p.html` if you need NAT traversal.
- **Fork / Export / Import** — leave with your data; start a new group with the same history pointer
  and new rules.

## Run
```
python server.py        # http://127.0.0.1:8898
python relay.py         # http://127.0.0.1:8899 (optional; run anywhere)
```
Windows: `./run.ps1` starts both. The P2P room is at `http://127.0.0.1:8898/p2p`.

## Test
```
python -m pytest -q tests        # 14 tests
```

## Protocol (v1)
Event = `{v, group, seq, prev, type, author, ts, payload, sig}`; `sig` is Ed25519 over canonical JSON;
`prev` is SHA-256 of the previous event. Types: `genesis · post · join · leave · rule · pin`.
Policy is data: `{join, post, max_len, banned[]}`. Rule changes are signed `rule` events; clients
apply the latest. A relay cannot enforce or edit anything.

## Non-corporate by construction
- No central service, no account server, no analytics, no third-party assets.
- Keys and data live in `data/`; the server binds `127.0.0.1` only.
- Anybody can run a relay; clients can use several. Leaving is exporting.

## Limits
- Text events only (no media blobs yet), no mobile app, no global search by design.
- Local server stores private keys unencrypted on disk — protect the folder.
- Moderation is client-side policy + exit. That is the design.
- P2P has no TURN: direct/LAN by default; add a relay of your own for hard NATs.


## Palette — Civic Glass
Warm ink #070A0C, bone text #F4EFE6, brass action #E3B04B, verdigris trust #6FE0B8, coral dissent
#EF8A70. Full tokens, rules and measured contrast: PALETTE.md. Change the CSS variables at the top
of client/index.html and the whole surface follows.
