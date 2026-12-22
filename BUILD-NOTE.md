# COMMONS — group-decentralized social platform (build note)
**Date:** 2026-12-19 · **Location:** `group-social`
**Tree hash:** `dec8df77a695ffb3…` · **Tests:** 14 passed · **Runs:** server :8898, relay :8899

---

## 1. What it is
A working social platform where the **group is the platform**: a signed, portable bundle of policy,
membership and append-only log. No accounts, no central server, no ads, no telemetry. Any client can
render a group; any relay can carry it; the client enforces the rules; exit is exporting.

## 2. Feature status

| Feature | Status | Evidence |
|---|---|---|
| **Groups** | working | create/join/fork/export/import; chain verified |
| **Chat** | working | signed messages as bubbles; live refresh (4 s) |
| **Wire (news)** | working | BBC feed pulled (34 items); 2 headlines rolled into a group; chain verified at 7 events |
| **My Solo** | working | first private entry signed and verified; never published |
| **Spadial map** | working | 2 groups / 3 memberships rendered; fork edge dashed |
| **P2P chat + voice** | implemented | manual offer/answer, WebRTC data channel, mic, spatial pan; **not yet pair-tested across two machines** |
| **Relay** | working | 5/5 events published; sync returned `same` |
| **Policy** | working | non-member post → 403; banned term → 403; chain unchanged |
| **Tamper detection** | working | modified payload → `chain_ok = False` (bad signature) |
| **Civic Glass palette** | applied | measured contrast in `PALETTE.md` |

## 3. End-to-end demo (from `data/DEMO-RUN.txt`)
- identities: alice, bob (Ed25519, 12-hex fingerprints)
- group: `the commons`, open join, banned `spam`
- posts seq 2–3; non-member post rejected; bob joins seq 4; banned post rejected
- relay publish 5/5; sync `same`
- fork `g1_d6e1d148…` from `g1_3575a024…`, fork point = original head
- original: 5 events, 2 members, verified; fork: 1 event, 1 member, verified
- tamper test: verified false

Wire run (separate): BBC News feed → 34 items; rolled 2 → group at 7 events, verified.

## 4. Palette — Civic Glass
Warm ink `#070A0C`, bone `#F4EFE6`, brass action `#E3B04B` (light `#F7D488`), verdigris trust
`#6FE0B8`, coral dissent `#EF8A70`. Contrast: bone/ink 17.33:1, ink/brass 9.50:1, verdigris/ink
11.80:1, coral/ink 7.73:1 — all AA, most AAA. Rules: brass = action only, verdigris = verified,
coral = fork/error, glass stays neutral. Full table in `PALETTE.md`.

## 5. API (local, 127.0.0.1)
```
GET  /                     client
GET  /p2p                  peer-to-peer room
GET  /api/state            identities + groups
POST /api/identity         {handle}
POST /api/groups           {handle, name, policy}
GET  /api/groups/<gid>     group + events + members + verify
POST /api/groups/<gid>/post|join|leave|rule|fork|invite
GET  /api/groups/<gid>/export
POST /api/groups/import    {bundle}
POST /api/groups/<gid>/relay/publish|sync
GET  /api/solo?handle=     private signed journal
POST /api/solo             {handle, text}
GET  /api/wire?url=        RSS/Atom via your server (SSRF guard)
POST /api/wire/roll        {handle, group, url, limit}
GET  /api/spadial          spatial graph
GET  /api/relay/health     relay probe (proxied, CORS-safe)
```
Relay: `POST /events`, `GET /events?group=&since=`, `GET /groups`, `GET /health` (8,899).

## 6. Test and run
```
python -m pytest -q tests     # 14 passed
python relay.py               # :8899
python server.py              # :8898
./run.ps1                     # both
```

## 7. Files and hashes
| File | Bytes | SHA-256 (first 16) |
|---|---:|---|
| `server.py` | 16,469 | `eed68eb184c00345` |
| `relay.py` | 5,378 | `4f9b68306dcf8f78` |
| `commons/core.py` | 12,129 | `f81e2b1946cf3775` |
| `commons/store.py` | 3,340 | `d423147c57233fb5` |
| `client/index.html` | 26,730 | `21dd07b13ba46ebd` |
| `client/p2p.html` | 12,940 | `f39bbb46a3a2022f` |
| `tests/test_core.py` | 5,563 | `dd5097b6fc77e847` |
| `README.md` | 2,945 | `50837f3b988b47a7` |
| `PALETTE.md` | 2,052 | `97e48ab0b7bef09d` |
| Tree | — | `dec8df77a695ffb3…` |

## 8. Limits (stated, not hidden)
- Text events only; no media blobs.
- P2P is LAN-first with no TURN; hard NATs need your own relay. Pair-test still pending.
- Keys are stored unencrypted in `data/` (local trust model); add a passphrase before shared machines.
- No global search — by design. Discovery is links + Spadial.
- Wire pulls feeds server-side; private/loopback targets are blocked unless explicitly allowed.
- Moderation is client policy + exit. A malicious client can display anything; the chain proves what
  was signed, not what is true.
