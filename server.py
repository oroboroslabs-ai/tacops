"""Commons local server — client + local-first API on 127.0.0.1.

No accounts, no telemetry, no remote service. The relay is separate and dumb.
"""
from __future__ import annotations

import copy
import ipaddress
import json
import os
import re
import secrets
import socket
import threading
import time
import sys
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commons import core as C
from commons import vault as V
from commons.keystore import MasterKey
from commons.store import Store

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("COMMONS_DATA", ROOT / "data"))
STORE = Store(str(DATA))
KEYSTORE = MasterKey(DATA)
HOST = os.environ.get("COMMONS_HOST", "127.0.0.1")
PORT = int(os.environ.get("COMMONS_PORT", "8898"))
RELAY_DEFAULT = os.environ.get("COMMONS_RELAY", "http://127.0.0.1:8899")
OLLAMA = os.environ.get("COMMONS_OLLAMA", "http://127.0.0.1:11434")
AGENT_MODEL = os.environ.get("COMMONS_AGENT_MODEL", "fable-one:latest")

PLATFORM_IDS = {"facebook", "x", "google", "reddit", "youtube", "instagram", "linkedin", "tiktok"}

PLATFORMS = [
    {"id": "facebook", "name": "Facebook", "kind": "profile",
     "env": ["FACEBOOK_CLIENT_ID", "FACEBOOK_CLIENT_SECRET"],
     "share": "https://www.facebook.com/sharer/sharer.php?u={url}",
     "note": "Page posting needs a Meta app with pages_manage_posts review."},
    {"id": "x", "name": "X", "kind": "profile",
     "env": ["X_CLIENT_ID", "X_CLIENT_SECRET"],
     "share": "https://twitter.com/intent/tweet?text={text}",
     "note": "Posting needs an X developer app with tweet.write."},
    {"id": "google", "name": "Google", "kind": "search",
     "env": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"],
     "share": "https://www.google.com/search?q={text}",
     "note": "Search only. Google has no general profile post API."},
    {"id": "reddit", "name": "Reddit", "kind": "profile",
     "env": ["REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET"],
     "share": "https://www.reddit.com/submit?title={title}&text={text}",
     "note": "Posting needs a Reddit app and the submit scope."},
    {"id": "youtube", "name": "YouTube", "kind": "video",
     "env": ["GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET"],
     "share": None,
     "note": "Video upload uses the YouTube Data API; no text-post intent."},
    {"id": "instagram", "name": "Instagram", "kind": "profile",
     "env": ["INSTAGRAM_CLIENT_ID", "INSTAGRAM_CLIENT_SECRET"],
     "share": None,
     "note": "Publishing needs the Instagram Graph API and a business account."},
    {"id": "linkedin", "name": "LinkedIn", "kind": "profile",
     "env": ["LINKEDIN_CLIENT_ID", "LINKEDIN_CLIENT_SECRET"],
     "share": "https://www.linkedin.com/sharing/share-offsite/?url={url}",
     "note": "Posting needs LinkedIn w_member_social and app review."},
    {"id": "tiktok", "name": "TikTok", "kind": "video",
     "env": ["TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET"],
     "share": None,
     "note": "Video publishing needs TikTok Content Posting API approval."},
]

MAX_BODY = 2 * 1024 * 1024
GID = re.compile(r"^g1_[0-9a-f]{24}$")
ROUTE = re.compile(r"^/api/groups/(g1_[0-9a-f]{24})(?:/([a-z]+))?$")
RELAY_ROUTE = re.compile(r"^/api/groups/(g1_[0-9a-f]{24})/relay/(publish|sync)$")
P2P_ROUTE = re.compile(r"^/api/p2p/rooms(?:/([A-Z2-9]{6}))?(?:/(offer|answer))?$")
P2P_ROOMS = {}
P2P_LOCK = threading.Lock()

SOLO = DATA / "solo"
SOLO.mkdir(parents=True, exist_ok=True)


def agent_generate(system: str, prompt: str, timeout: int = 240) -> str:
    body = json.dumps({"model": AGENT_MODEL, "system": system, "prompt": prompt,
                       "stream": False, "keep_alive": "10m",
                       "options": {"num_ctx": 4096, "num_predict": 320,
                                   "temperature": 0.35}}).encode()
    req = urllib.request.Request(OLLAMA + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        d = json.loads(r.read().decode())
    return str(d.get("response") or "").strip()


def solo_path(handle: str) -> Path:
    if not re.match(r"^[a-z0-9_-]{2,32}$", handle):
        raise ValueError("bad handle")
    return SOLO / f"{handle}.jsonl"


def load_solo(handle: str) -> list[dict]:
    p = solo_path(handle)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def append_solo(handle: str, entry: dict) -> None:
    with open(solo_path(handle), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def feed_guard(url: str) -> None:
    from urllib.parse import urlparse
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        raise ValueError("http(s) url required")
    if os.environ.get("COMMONS_ALLOW_LOCAL_FEEDS") == "1":
        return
    try:
        infos = socket.getaddrinfo(u.hostname, None)
    except OSError:
        raise ValueError("host does not resolve")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("local/private feed addresses are blocked")


def fetch_feed(url: str) -> dict:
    feed_guard(url)
    req = urllib.request.Request(url, headers={"User-Agent": "Commons/1.0 (+local)"})
    with urllib.request.urlopen(req, timeout=10) as r:
        raw = r.read(512 * 1024)
    return C.parse_feed(raw.decode("utf-8", "replace"))


def body_json(handler) -> dict:
    n = int(handler.headers.get("Content-Length") or 0)
    if n <= 0 or n > MAX_BODY:
        raise ValueError("empty or oversized body")
    obj = json.loads(handler.rfile.read(n).decode("utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("body must be an object")
    return obj


def relay_call(url: str, method: str = "GET", payload: dict | None = None, timeout: int = 20):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def group_state(gid: str):
    group = STORE.load_group(gid)
    events = STORE.load_events(gid)
    group = C.apply_policy(group, events)
    ok, why = C.chain_ok(events, gid)
    return group, events, ok, why, sorted(C.members(events))


def ensure_vault_identity(ident: dict) -> dict:
    if not ident.get("x25519_public") or not ident.get("x25519_private"):
        kp = V.keypair()
        ident["x25519_public"] = kp["public"]
        ident["x25519_private"] = kp["private"]
        STORE.save_identity(ident)
    return ident


def load_vault(gid: str) -> dict:
    vault = STORE.load_vault(gid)
    if vault.get("key"):
        epoch = int(vault.get("epoch", 1))
        vault["key_sealed"] = KEYSTORE.seal(V.b64d(vault["key"]), f"vault:{gid}:{epoch}")
        vault.pop("key", None)
        STORE.save_vault(gid, vault)
    return vault


def group_key(gid: str, vault: dict, epoch: int | None = None) -> bytes | None:
    ep = int(epoch or vault.get("epoch", 1))
    if ep == int(vault.get("epoch", 1)):
        sealed = vault.get("key_sealed")
    else:
        sealed = (vault.get("old_keys") or {}).get(str(ep))
    if not sealed:
        return None
    return KEYSTORE.open(sealed, f"vault:{gid}:{ep}")


def _idents_by_pub() -> dict:
    out = {}
    for row in STORE.list_identities():
        try:
            ident = STORE.load_identity(row["handle"])
            out[ident["public"]] = ident
        except Exception:
            pass
    return out


def vault_public(vault: dict) -> dict:
    if not vault:
        return {"ready": False, "alg": V.ALG, "members": 0, "epoch": 0}
    return {"ready": bool(vault.get("key_sealed")), "v": vault.get("v", 1),
            "alg": vault.get("alg", V.ALG), "epoch": vault.get("epoch", 1),
            "fingerprint": vault.get("fingerprint", ""),
            "created": vault.get("created", ""), "rotated": vault.get("rotated", ""),
            "members": len(vault.get("wrapped") or {})}


def new_group_vault(gid: str, ident: dict) -> dict:
    ensure_vault_identity(ident)
    key = os.urandom(32)
    vault = {"v": 1, "alg": V.ALG, "epoch": 1,
             "key_sealed": KEYSTORE.seal(key, f"vault:{gid}:1"),
             "fingerprint": V.fingerprint(key), "created": C.now(),
             "wrapped": {ident["public"]: V.wrap_key(ident["x25519_public"], key, gid)}}
    STORE.save_vault(gid, vault)
    return vault


def add_member_to_vault(gid: str, ident: dict) -> dict:
    vault = load_vault(gid)
    if not vault or not vault.get("key_sealed"):
        return vault
    ensure_vault_identity(ident)
    if ident["public"] not in (vault.get("wrapped") or {}):
        key = group_key(gid, vault)
        if not key:
            return vault
        vault.setdefault("wrapped", {})[ident["public"]] = V.wrap_key(
            ident["x25519_public"], key, gid)
        STORE.save_vault(gid, vault)
    return vault


def ensure_group_vault(gid: str, group: dict, events: list[dict]) -> dict:
    vault = load_vault(gid)
    if vault.get("key_sealed"):
        return vault
    by_pub = _idents_by_pub()
    members = sorted(C.members(events)) or [group.get("creator")]
    creator = by_pub.get(group.get("creator")) or next(iter(by_pub.values()), None)
    if not creator:
        return {}
    ensure_vault_identity(creator)
    key = os.urandom(32)
    wrapped = {}
    for pub in members:
        ident = by_pub.get(pub)
        if not ident:
            continue
        ensure_vault_identity(ident)
        wrapped[pub] = V.wrap_key(ident["x25519_public"], key, gid)
    vault = {"v": 1, "alg": V.ALG, "epoch": 1,
             "key_sealed": KEYSTORE.seal(key, f"vault:{gid}:1"),
             "fingerprint": V.fingerprint(key), "created": C.now(),
             "wrapped": wrapped}
    STORE.save_vault(gid, vault)
    return vault


def rotate_vault(gid: str, group: dict, events: list[dict], reason: str = "manual") -> dict:
    vault = load_vault(gid)
    if not vault.get("key_sealed"):
        vault = ensure_group_vault(gid, group, events)
    if not vault.get("key_sealed"):
        return vault
    old_epoch = int(vault.get("epoch", 1))
    vault.setdefault("old_keys", {})[str(old_epoch)] = vault["key_sealed"]
    if vault.get("wrapped"):
        vault.setdefault("old_wrapped", {})[str(old_epoch)] = vault["wrapped"]
    new_key = os.urandom(32)
    epoch = old_epoch + 1
    by_pub = _idents_by_pub()
    members = sorted(C.members(events)) or [group.get("creator")]
    wrapped = {}
    for pub in members:
        ident = by_pub.get(pub)
        if not ident:
            continue
        ensure_vault_identity(ident)
        wrapped[pub] = V.wrap_key(ident["x25519_public"], new_key, gid)
    vault.update({"epoch": epoch,
                  "key_sealed": KEYSTORE.seal(new_key, f"vault:{gid}:{epoch}"),
                  "fingerprint": V.fingerprint(new_key), "wrapped": wrapped,
                  "rotated": C.now(), "last_reason": reason})
    STORE.save_vault(gid, vault)
    return vault


def client_events(gid: str, events: list[dict]) -> list[dict]:
    vault = load_vault(gid)
    keys = {}
    out = []
    for raw in events:
        ev = copy.deepcopy(raw)
        payload = ev.get("payload") or {}
        if ev.get("type") == "post" and payload.get("cipher"):
            payload["encrypted"] = True
            epoch = int(payload.get("epoch", 1))
            if epoch not in keys:
                keys[epoch] = group_key(gid, vault, epoch)
            key = keys[epoch]
            if key:
                try:
                    text = V.open_sealed(key, payload["cipher"], f"{gid}:{ev['seq']}")
                    payload["text"] = text.decode("utf-8", "replace")
                except Exception:
                    payload["text"] = "[unable to decrypt this post]"
            else:
                payload["text"] = "[encrypted: no group key]"
            payload.pop("cipher", None)
        out.append(ev)
    return out

def p2p_prune():
    now = time.time()
    with P2P_LOCK:
        for code in [k for k, v in P2P_ROOMS.items() if now - v.get("created", 0) > 900]:
            P2P_ROOMS.pop(code, None)


def p2p_new() -> str:
    p2p_prune()
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    with P2P_LOCK:
        while True:
            code = "".join(secrets.choice(alphabet) for _ in range(6))
            if code not in P2P_ROOMS:
                P2P_ROOMS[code] = {"created": time.time(), "offer": None, "answer": None}
                return code


def p2p_get(code: str) -> dict | None:
    p2p_prune()
    with P2P_LOCK:
        room = P2P_ROOMS.get(code)
        if not room:
            return None
        return dict(room)


def p2p_set(code: str, kind: str, sdp: dict):
    with P2P_LOCK:
        room = P2P_ROOMS.get(code)
        if not room:
            return False
        room[kind] = sdp
        return True


def platform_rows() -> list[dict]:
    rows = []
    for p in PLATFORMS:
        present = [name for name in p["env"] if os.environ.get(name)]
        rows.append({k: p[k] for k in ("id", "name", "kind", "share", "note")}
                    | {"oauth_ready": len(present) == len(p["env"]),
                       "missing": [n for n in p["env"] if not os.environ.get(n)]})
    return rows


class Handler(BaseHTTPRequestHandler):
    server_version = "Commons/1.0"

    def log_message(self, fmt, *args):
        pass

    def send_json(self, obj, code: int = 200):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def send_file(self, path: Path, ctype: str):
        if not path.exists():
            return self.send_json({"ok": False, "error": "not found"}, 404)
        raw = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def fail(self, msg: str, code: int = 400):
        self.send_json({"ok": False, "error": msg}, code)

    def do_GET(self):
        try:
            path = self.path.split("?")[0]
            if path in ("/", "/index.html"):
                return self.send_file(ROOT / "client" / "index.html", "text/html; charset=utf-8")
            if path in ("/tacops", "/tacops.html"):
                return self.send_file(ROOT / "client" / "tacops.html", "text/html; charset=utf-8")
            if path == "/tacops.css":
                return self.send_file(ROOT / "client" / "tacops.css", "text/css; charset=utf-8")
            if path == "/tacops.js":
                return self.send_file(ROOT / "client" / "tacops.js", "application/javascript; charset=utf-8")
            if path in ("/p2p", "/p2p.html"):
                return self.send_file(ROOT / "client" / "p2p.html", "text/html; charset=utf-8")
            pm = P2P_ROUTE.match(path)
            if pm and pm.group(1) and not pm.group(2):
                room = p2p_get(pm.group(1))
                if not room:
                    return self.fail("room not found", 404)
                return self.send_json({"ok": True, "room": pm.group(1),
                                       "offer": room.get("offer"),
                                       "answer": room.get("answer")})
            if path == "/api/platforms":
                return self.send_json({"ok": True, "platforms": platform_rows()})
            if path == "/api/state":
                groups = []
                for g in STORE.list_groups():
                    ev = STORE.load_events(g["id"])
                    groups.append({**g, "events": len(ev), "head": C.head(ev),
                                   "vault": vault_public(load_vault(g["id"]))})
                preview = None
                if groups:
                    pg, pev, pok, pwhy, pmem = group_state(groups[0]["id"])
                    preview = {"group": pg, "events": client_events(groups[0]["id"], pev),
                               "members": pmem, "head": C.head(pev),
                               "verify": {"ok": pok, "reason": pwhy},
                               "vault": vault_public(load_vault(groups[0]["id"]))}
                return self.send_json({"ok": True, "identities": STORE.list_identities(),
                                       "groups": groups, "preview": preview,
                                       "relay": RELAY_DEFAULT})
            if path == "/api/relay/health":
                try:
                    return self.send_json({"ok": True, **relay_call(RELAY_DEFAULT + "/health", timeout=2)})
                except Exception as e:
                    return self.send_json({"ok": False, "error": f"{type(e).__name__}: {e}"})
            if path == "/api/vault/status":
                from urllib.parse import parse_qs, urlparse
                q = parse_qs(urlparse(self.path).query)
                gid = (q.get("group") or [""])[0]
                if not gid:
                    return self.fail("group required")
                return self.send_json({"ok": True, "group": gid,
                                       "vault": vault_public(load_vault(gid))})
            if path == "/api/solo":
                from urllib.parse import parse_qs, urlparse
                q = parse_qs(urlparse(self.path).query)
                handle = (q.get("handle") or [""])[0]
                entries = load_solo(handle)
                return self.send_json({"ok": True, "handle": handle, "entries": entries,
                                       "verified": all(C.verify_solo(e) for e in entries)})
            if path == "/api/wire":
                from urllib.parse import parse_qs, urlparse
                q = parse_qs(urlparse(self.path).query)
                url = (q.get("url") or [""])[0]
                if not url:
                    return self.fail("url required")
                return self.send_json({"ok": True, "url": url, **fetch_feed(url)})
            if path == "/api/spadial":
                groups = STORE.list_groups()
                logs = {g["id"]: STORE.load_events(g["id"]) for g in groups}
                return self.send_json({"ok": True, **C.build_spadial(groups, logs)})
            if path == "/api/groups":
                return self.send_json({"ok": True, "groups": [
                    {**g, "events": len(STORE.load_events(g["id"])),
                     "vault": vault_public(load_vault(g["id"]))}
                    for g in STORE.list_groups()]})
            m = ROUTE.match(path)
            if m and m.group(2) is None:
                gid = m.group(1)
                group, events, ok, why, mem = group_state(gid)
                return self.send_json({"ok": True, "group": group,
                                       "events": client_events(gid, events),
                                       "members": mem, "head": C.head(events),
                                       "vault": vault_public(load_vault(gid)),
                                       "verify": {"ok": ok, "reason": why}})
            if m and m.group(2) == "export":
                gid = m.group(1)
                group, events, ok, why, _ = group_state(gid)
                if not ok:
                    return self.fail(why, 409)
                bundle = C.export_bundle(group, events)
                raw = json.dumps(bundle, ensure_ascii=False).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Disposition", f'attachment; filename="{gid}.commons.json"')
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            return self.fail("not found", 404)
        except FileNotFoundError:
            return self.fail("not found", 404)
        except Exception as e:
            return self.fail(f"{type(e).__name__}: {e}", 400)

    def do_POST(self):
        try:
            path = self.path.split("?")[0]
            b = body_json(self)

            pm = P2P_ROUTE.match(path)
            if pm:
                code, kind = pm.group(1), pm.group(2)
                if not code:
                    return self.send_json({"ok": True, "room": p2p_new()})
                if kind not in ("offer", "answer"):
                    return self.fail("offer or answer required", 400)
                sdp = b.get("sdp") if isinstance(b.get("sdp"), dict) else b
                if not p2p_set(code, kind, sdp):
                    return self.fail("room not found", 404)
                return self.send_json({"ok": True, "room": code, "kind": kind})

            if path == "/api/identity":
                handle = str(b.get("handle") or "").strip().lower()
                if not re.match(r"^[a-z0-9_-]{2,32}$", handle):
                    return self.fail("handle: 2-32 chars a-z 0-9 _ -")
                ident = C.keygen(handle)
                ensure_vault_identity(ident)
                STORE.save_identity(ident)
                return self.send_json({"ok": True, "identity":
                                       {k: ident[k] for k in ("handle", "public", "x25519_public", "created")}})

            if path == "/api/agent/draft":
                gid = str(b.get("group") or "")
                mode = str(b.get("mode") or "draft")
                group, events, ok, why, mem = group_state(gid)
                if not ok:
                    return self.fail(why, 409)
                safe_events = client_events(gid, events)
                ctx = "\n".join(
                    f'[{e["type"]}] {e["author"][:8]}: {json.dumps(e.get("payload"), ensure_ascii=False)[:400]}'
                    for e in safe_events[-14:])
                system = ("You are Fable, a local assistant inside TacOps, a group-owned social app. "
                          "You never post and you never act on your own. You produce text for the user to "
                          "review, edit and send themselves. Be concise, plain, no preamble.")
                user_text = str(b.get("text") or "").strip()
                if mode == "summarize":
                    prompt = "Summarize this group's recent activity in at most five lines.\n\n" + ctx
                elif mode == "actions":
                    prompt = "List concrete action items, one per line, with owners if named.\n\n" + ctx
                else:
                    prompt = ("Draft a short message the user could post to this group. Intent: "
                              f"{user_text or 'add something useful'}.\nOne paragraph, plain text.\n\n" + ctx)
                try:
                    text = agent_generate(system, prompt)
                except Exception as e:
                    return self.send_json({"ok": False, "error": f"commander offline: {type(e).__name__}"}, 503)
                return self.send_json({"ok": True, "mode": mode, "model": AGENT_MODEL, "text": text})

            if path == "/api/solo":
                ident = STORE.load_identity(str(b.get("handle") or ""))
                text = str(b.get("text") or "").strip()
                if not text:
                    return self.fail("text required")
                entry = C.solo_entry(ident, text)
                append_solo(ident["handle"], entry)
                return self.send_json({"ok": True, "entry": entry})

            if path == "/api/wire/roll":
                ident = STORE.load_identity(str(b.get("handle") or ""))
                gid = str(b.get("group") or "")
                url = str(b.get("url") or "")
                limit = max(1, min(int(b.get("limit") or 3), 10))
                if not url:
                    return self.fail("url required")
                group, events, ok, why, _ = group_state(gid)
                if not ok:
                    return self.fail(why, 409)
                feed = fetch_feed(url)
                posted, skipped = 0, 0
                for item in feed["items"][:limit]:
                    text = item["title"]
                    if item.get("link"):
                        text += "\n" + item["link"]
                    if item.get("summary"):
                        text += "\n\n" + item["summary"]
                    ev = C.append(ident, group, events, "post", {"text": text[:C.MAX_TEXT]})
                    allowed, reason = C.check_policy(group, ev, events)
                    if not allowed:
                        skipped += 1
                        continue
                    STORE.append_event(gid, ev)
                    events = events + [ev]
                    posted += 1
                return self.send_json({"ok": True, "posted": posted, "skipped": skipped,
                                       "feed": feed["title"]})

            if path == "/api/groups":
                ident = STORE.load_identity(str(b.get("handle") or ""))
                name = str(b.get("name") or "").strip()[:80]
                if not name:
                    return self.fail("name required")
                policy = b.get("policy") if isinstance(b.get("policy"), dict) else None
                group, events = C.new_group(name, ident, policy)
                STORE.save_group(group)
                STORE.rewrite_log(group["id"], events)
                vault = new_group_vault(group["id"], ident)
                return self.send_json({"ok": True, "group": group,
                                       "vault": vault_public(vault)})

            if path == "/api/groups/import":
                group, events = C.import_bundle(b.get("bundle"))
                if STORE.group_path(group["id"]).exists():
                    return self.fail("group already exists", 409)
                STORE.save_group(group)
                STORE.rewrite_log(group["id"], events)
                return self.send_json({"ok": True, "group": group, "events": len(events)})

            rm = RELAY_ROUTE.match(path)
            if rm:
                gid, op = rm.group(1), rm.group(2)
                group, events, ok, why, _ = group_state(gid)
                if not ok:
                    return self.fail(why, 409)
                relay = str(b.get("relay") or RELAY_DEFAULT).rstrip("/")
                if op == "publish":
                    sent = 0
                    for ev in events:
                        try:
                            relay_call(relay + "/events", "POST", {"event": ev})
                            sent += 1
                        except Exception:
                            pass
                    return self.send_json({"ok": True, "published": sent, "total": len(events)})
                remote = relay_call(relay + f"/events?group={gid}&since=0")
                rev = remote.get("events") or []
                if not rev:
                    return self.send_json({"ok": True, "status": "relay empty"})
                rok, rwhy = C.chain_ok(rev, gid)
                if not rok:
                    return self.fail("relay chain invalid: " + rwhy, 409)
                merged, status = C.merge(events, rev)
                if status == "extended":
                    STORE.rewrite_log(gid, merged)
                return self.send_json({"ok": True, "status": status, "events": len(merged),
                                       "head": C.head(merged)})

            m = ROUTE.match(path)
            if not m:
                return self.fail("not found", 404)
            gid, action = m.group(1), m.group(2)
            group, events, ok, why, mem = group_state(gid)
            if not ok:
                return self.fail(why, 409)
            ident = STORE.load_identity(str(b.get("handle") or ""))

            if action == "remove":
                STORE.delete_group(gid)
                return self.send_json({"ok": True, "removed": gid})

            if action == "rotate":
                if ident["public"] != group.get("creator"):
                    return self.fail("only the creator may rotate the group key", 403)
                vault = rotate_vault(gid, group, events, "manual")
                return self.send_json({"ok": True, "vault": vault_public(vault)})

            checked = False
            if action == "post":
                text = str(b.get("text") or "")[:C.MAX_TEXT]
                platforms = [str(x) for x in (b.get("platforms") or [])
                             if str(x) in PLATFORM_IDS][:7]
                meta = {"platforms": platforms, "publish": "cover"}
                probe = C.append(ident, group, events, "post", {"text": text, **meta})
                allowed, reason = C.check_policy(group, probe, events)
                if not allowed:
                    return self.fail("policy: " + reason, 403)
                vault = load_vault(gid)
                if not vault.get("key_sealed"):
                    vault = ensure_group_vault(gid, group, events)
                key = group_key(gid, vault)
                if key:
                    epoch = int(vault.get("epoch", 1))
                    aad = f"{gid}:{len(events) + 1}"
                    sealed = V.seal(key, text.encode("utf-8"), aad)
                    ev = C.append(ident, group, events, "post",
                                  {"cipher": sealed, "enc": True,
                                   "epoch": epoch, **meta})
                else:
                    ev = probe
                checked = True
            elif action == "join":
                payload = {"invite": b.get("invite"), "exp": b.get("exp")} if b.get("invite") else {}
                ev = C.append(ident, group, events, "join", payload)
            elif action == "leave":
                ev = C.append(ident, group, events, "leave", {})
            elif action == "rule":
                pol = b.get("policy")
                if not isinstance(pol, dict):
                    return self.fail("policy object required")
                ev = C.append(ident, group, events, "rule", {"policy": pol})
            elif action == "invite":
                invitee = str(b.get("invitee") or "").strip()
                ttl = int(b.get("ttl") or 3600)
                inv = C.make_invite(group, ident, invitee, ttl)
                return self.send_json({"ok": True, **inv})
            elif action == "fork":
                new_name = str(b.get("name") or (group["name"] + " (fork)")).strip()[:80]
                patch = b.get("policy") if isinstance(b.get("policy"), dict) else None
                ng, nlog = C.fork(group, events, ident, new_name, patch)
                STORE.save_group(ng)
                STORE.rewrite_log(ng["id"], nlog)
                return self.send_json({"ok": True, "group": ng, "forked_from": gid,
                                       "fork_point": ng.get("fork_point")})
            else:
                return self.fail("unknown action", 404)

            if not checked:
                allowed, reason = C.check_policy(group, ev, events)
                if not allowed:
                    return self.fail("policy: " + reason, 403)
            STORE.append_event(gid, ev)
            if action == "join":
                add_member_to_vault(gid, ident)
            if action == "leave":
                rotate_vault(gid, group, events + [ev], "leave")
            if action == "rule":
                group = C.apply_policy(group, [ev])
                STORE.save_group(group)
            return self.send_json({"ok": True, "event": ev, "seq": ev["seq"],
                                   "head": C.head(STORE.load_events(gid))})

        except FileNotFoundError as e:
            return self.fail(f"identity not found: {e}", 404)
        except ValueError as e:
            return self.fail(str(e), 400)
        except Exception as e:
            return self.fail(f"{type(e).__name__}: {e}", 500)


def main():
    print(f"Commons · local-first · http://127.0.0.1:{PORT}", flush=True)
    print(f"data: {DATA}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
