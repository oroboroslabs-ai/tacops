"""Commons — group-decentralized social protocol core.

No accounts, no server authority, no telemetry. A group is a signed, portable
bundle: policy + membership + append-only log. Any client can render it; any
relay can carry it; nobody can rewrite it without breaking the chain.
"""
from __future__ import annotations

import base64
import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

V = 1
MAX_TEXT = 5000
DEFAULT_POLICY = {
    "join": "open",
    "post": "members",
    "max_len": MAX_TEXT,
    "banned": [],
}


def b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha(obj) -> str:
    return hashlib.sha256(canon(obj)).hexdigest()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def keygen(handle: str) -> dict:
    priv = Ed25519PrivateKey.generate()
    return {
        "v": V,
        "handle": handle,
        "public": priv.public_key().public_bytes_raw().hex(),
        "private": b64e(priv.private_bytes_raw()),
        "created": now(),
    }


def identity_from_public(pub_hex: str, handle: str = "") -> dict:
    return {"v": V, "handle": handle, "public": pub_hex, "created": now()}


def sign(identity: dict, body: dict) -> str:
    priv = Ed25519PrivateKey.from_private_bytes(b64d(identity["private"]))
    return b64e(priv.sign(canon(body)))


def verify_sig(pub_hex: str, body: dict, sig_b64: str) -> bool:
    try:
        pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex))
        pub.verify(b64d(sig_b64), canon(body))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def event(identity: dict, group_id: str, seq: int, prev: str | None,
          etype: str, payload: dict) -> dict:
    body = {
        "v": V,
        "group": group_id,
        "seq": seq,
        "prev": prev,
        "type": etype,
        "author": identity["public"],
        "ts": now(),
        "payload": payload,
    }
    body["sig"] = sign(identity, body)
    return body


def verify_event(ev: dict) -> bool:
    if not isinstance(ev, dict) or "sig" not in ev:
        return False
    body = {k: v for k, v in ev.items() if k != "sig"}
    return verify_sig(ev.get("author", ""), body, ev["sig"])


def chain_ok(events: list[dict], group_id: str) -> tuple[bool, str]:
    if not events:
        return False, "empty log"
    if events[0].get("type") != "genesis" or events[0].get("prev") is not None:
        return False, "first event is not genesis"
    prev = None
    for i, ev in enumerate(events, 1):
        if ev.get("group") != group_id:
            return False, f"seq {i}: wrong group"
        if ev.get("seq") != i:
            return False, f"seq {i}: out of order"
        if ev.get("prev") != prev:
            return False, f"seq {i}: prev mismatch"
        if not verify_event(ev):
            return False, f"seq {i}: bad signature"
        prev = sha(ev)
    return True, "ok"


def head(events: list[dict]) -> str | None:
    return sha(events[-1]) if events else None


def members(events: list[dict]) -> set[str]:
    out = set()
    if events:
        out.add(events[0]["author"])
    for ev in events:
        if ev.get("type") == "join":
            out.add(ev["author"])
        if ev.get("type") == "leave":
            out.discard(ev["author"])
    return out


def new_group(name: str, creator: dict, policy: dict | None = None,
              forked_from: str | None = None, fork_point: str | None = None) -> tuple[dict, list[dict]]:
    pol = dict(DEFAULT_POLICY)
    if policy:
        pol.update(policy)
    gid = "g1_" + hashlib.sha256(canon({
        "name": name, "creator": creator["public"], "nonce": secrets.token_hex(8), "ts": now()
    })).hexdigest()[:24]
    group = {
        "v": V,
        "id": gid,
        "name": name,
        "creator": creator["public"],
        "created": now(),
        "policy": pol,
        "forked_from": forked_from,
        "fork_point": fork_point,
    }
    gen = event(creator, gid, 1, None, "genesis", {"group": group})
    return group, [gen]


def append(identity: dict, group: dict, events: list[dict], etype: str, payload: dict) -> dict:
    seq = len(events) + 1
    prev = sha(events[-1]) if events else None
    return event(identity, group["id"], seq, prev, etype, payload)


def check_policy(group: dict, ev: dict, events: list[dict]) -> tuple[bool, str]:
    pol = group.get("policy") or DEFAULT_POLICY
    mem = members(events)
    if ev["type"] == "genesis":
        return True, "ok"
    if ev["type"] == "join":
        if pol.get("join", "open") == "open":
            return True, "ok"
        invite = (ev.get("payload") or {}).get("invite")
        if not invite:
            return False, "invite required"
        body = {"group": group["id"], "invitee": ev["author"], "exp": (ev.get("payload") or {}).get("exp")}
        if not verify_sig(group["creator"], body, invite):
            return False, "bad invite"
        try:
            exp = datetime.strptime(body["exp"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except Exception:
            return False, "bad invite expiry"
        if exp < datetime.now(timezone.utc):
            return False, "invite expired"
        return True, "ok"
    if ev["type"] == "post":
        if ev["author"] not in mem:
            return False, "not a member"
        text = str((ev.get("payload") or {}).get("text") or "")
        if len(text) > int(pol.get("max_len", MAX_TEXT)):
            return False, "too long"
        low = text.lower()
        for w in pol.get("banned", []):
            if w and str(w).lower() in low:
                return False, f"banned term: {w}"
        if not text.strip():
            return False, "empty post"
        return True, "ok"
    if ev["type"] == "rule":
        if ev["author"] != group["creator"]:
            return False, "only creator may change rules"
        newp = (ev.get("payload") or {}).get("policy") or {}
        if not isinstance(newp, dict):
            return False, "bad policy"
        return True, "ok"
    if ev["type"] in ("pin", "leave"):
        if ev["author"] not in mem:
            return False, "not a member"
        return True, "ok"
    return False, f"unknown type: {ev['type']}"


def apply_policy(group: dict, events: list[dict]) -> dict:
    out = json.loads(json.dumps(group))
    for ev in events:
        if ev.get("type") == "rule":
            out["policy"] = {**(out.get("policy") or {}), **(ev["payload"].get("policy") or {})}
    return out


def make_invite(group: dict, creator: dict, invitee_pub: str, ttl_s: int = 3600) -> dict:
    exp = (datetime.now(timezone.utc) + timedelta(seconds=ttl_s)).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = {"group": group["id"], "invitee": invitee_pub, "exp": exp}
    return {"invite": sign(creator, body), "exp": exp}


def export_bundle(group: dict, events: list[dict]) -> dict:
    return {"v": V, "group": group, "events": events, "head": head(events)}


def import_bundle(bundle: dict) -> tuple[dict, list[dict]]:
    if not isinstance(bundle, dict) or bundle.get("v") != V:
        raise ValueError("not a commons bundle")
    group, events = bundle.get("group"), bundle.get("events")
    if not group or not isinstance(events, list):
        raise ValueError("bundle missing group/events")
    ok, why = chain_ok(events, group["id"])
    if not ok:
        raise ValueError("invalid chain: " + why)
    gen_group = (events[0].get("payload") or {}).get("group")
    if gen_group != group:
        raise ValueError("group does not match genesis")
    if bundle.get("head") and bundle["head"] != head(events):
        raise ValueError("head mismatch")
    return group, events


def fork(group: dict, events: list[dict], forker: dict, new_name: str, policy_patch: dict | None = None):
    pol = {**group.get("policy", {}), **(policy_patch or {})}
    ng, nlog = new_group(new_name, forker, pol, forked_from=group["id"], fork_point=head(events))
    return ng, nlog


def merge(local: list[dict], remote: list[dict]) -> tuple[list[dict], str]:
    """Return (merged, status). status: same|extended|behind|fork"""
    n = min(len(local), len(remote))
    for i in range(n):
        if sha(local[i]) != sha(remote[i]):
            return local, f"fork at seq {i + 1}"
    if len(remote) > len(local):
        return remote, "extended"
    if len(local) > len(remote):
        return local, "behind"
    return local, "same"


# ---------------------------------------------------------------- solo space

def solo_entry(identity: dict, text: str) -> dict:
    body = {"v": V, "author": identity["public"], "handle": identity["handle"],
            "ts": now(), "text": str(text)[:MAX_TEXT]}
    body["sig"] = sign(identity, body)
    return body


def verify_solo(entry: dict) -> bool:
    if not isinstance(entry, dict) or "sig" not in entry:
        return False
    body = {k: v for k, v in entry.items() if k != "sig"}
    return verify_sig(entry.get("author", ""), body, entry["sig"])


# ---------------------------------------------------------------- news wire

def _clean(s: str, limit: int = 280) -> str:
    import html
    import re as _re
    s = _re.sub(r"<[^>]+>", " ", str(s or ""))
    s = html.unescape(s)
    return " ".join(s.split())[:limit]


def parse_feed(xml_text: str) -> dict:
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml_text)
    def local(tag: str) -> str:
        return tag.split("}")[-1].lower()
    title = ""
    items = []
    for el in root.iter():
        if local(el.tag) == "title" and not title:
            title = _clean(el.text or "", 120)
    for el in root.iter():
        if local(el.tag) not in ("item", "entry"):
            continue
        row = {"title": "", "link": "", "date": "", "summary": ""}
        for child in el:
            name = local(child.tag)
            if name == "title":
                row["title"] = _clean(child.text or "", 200)
            elif name == "link":
                row["link"] = (child.text or "").strip() or child.attrib.get("href", "")
            elif name in ("pubdate", "updated", "published", "date"):
                row["date"] = _clean(child.text or "", 60)
            elif name in ("description", "summary", "content"):
                row["summary"] = _clean("".join(child.itertext()), 280)
        if row["title"]:
            items.append(row)
    return {"title": title or "feed", "items": items[:60]}


# ---------------------------------------------------------------- spadial

def build_spadial(groups: list[dict], logs: dict[str, list[dict]]) -> dict:
    nodes, edges = [], []
    for g in groups:
        gid = g["id"]
        ev = logs.get(gid) or []
        mem = sorted(members(ev))
        nodes.append({"id": gid, "type": "group", "label": g.get("name", gid),
                      "events": len(ev), "members": len(mem),
                      "forked_from": g.get("forked_from")})
        for pub in mem:
            mid = "m_" + pub[:16]
            nodes.append({"id": mid, "type": "member", "label": pub[:10],
                          "group": gid, "author": pub})
            edges.append({"a": gid, "b": mid, "kind": "member"})
        if g.get("forked_from"):
            edges.append({"a": gid, "b": g["forked_from"], "kind": "fork"})
    return {"nodes": nodes, "edges": edges}
