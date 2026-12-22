"""Commons relay — a dumb pipe. Stores signed events, serves them back.

It has no accounts, no policy, no moderation and no authority: it cannot edit a
group, only carry it. Anybody can run one; clients can use several.
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commons import core as C

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("COMMONS_RELAY_DATA", ROOT / "data" / "relay"))
HOST, PORT = "127.0.0.1", int(os.environ.get("COMMONS_RELAY_PORT", "8899"))
DATA.mkdir(parents=True, exist_ok=True)


def log_path(gid: str) -> Path:
    return DATA / f"{gid}.jsonl"


def load(gid: str) -> list[dict]:
    p = log_path(gid)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def append(gid: str, ev: dict) -> None:
    with open(log_path(gid), "a", encoding="utf-8") as fh:
        fh.write(json.dumps(ev, ensure_ascii=False) + "\n")


class Handler(BaseHTTPRequestHandler):
    server_version = "CommonsRelay/1.0"

    def log_message(self, fmt, *args):
        pass

    def send_json(self, obj, code=200):
        raw = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        try:
            if self.path == "/health":
                groups = [p.stem for p in DATA.glob("*.jsonl")]
                return self.send_json({"ok": True, "service": "commons-relay", "groups": len(groups)})
            if self.path == "/groups":
                rows = []
                for p in sorted(DATA.glob("*.jsonl")):
                    events = load(p.stem)
                    rows.append({"group": p.stem, "events": len(events), "head": C.head(events)})
                return self.send_json({"ok": True, "groups": rows})
            if self.path.startswith("/events?"):
                from urllib.parse import parse_qs, urlparse
                q = parse_qs(urlparse(self.path).query)
                gid = (q.get("group") or [""])[0]
                since = int((q.get("since") or ["0"])[0])
                if not gid:
                    return self.send_json({"ok": False, "error": "group required"}, 400)
                events = load(gid)[since:]
                return self.send_json({"ok": True, "group": gid, "events": events,
                                       "head": C.head(load(gid))})
            return self.send_json({"ok": False, "error": "not found"}, 404)
        except Exception as e:
            return self.send_json({"ok": False, "error": f"{type(e).__name__}: {e}"}, 400)

    def do_POST(self):
        try:
            if self.path != "/events":
                return self.send_json({"ok": False, "error": "not found"}, 404)
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > 2 * 1024 * 1024:
                return self.send_json({"ok": False, "error": "empty or oversized"}, 400)
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            ev = (body or {}).get("event")
            if not isinstance(ev, dict) or not C.verify_event(ev):
                return self.send_json({"ok": False, "error": "bad signature"}, 400)
            gid, seq = ev.get("group"), ev.get("seq")
            if not isinstance(gid, str) or not gid.startswith("g1_"):
                return self.send_json({"ok": False, "error": "bad group"}, 400)
            events = load(gid)
            if seq == len(events) + 1:
                if seq == 1:
                    if ev.get("type") != "genesis" or ev.get("prev") is not None:
                        return self.send_json({"ok": False, "error": "first event must be genesis"}, 400)
                elif ev.get("prev") != C.sha(events[-1]):
                    return self.send_json({"ok": False, "error": "prev mismatch"}, 409)
                append(gid, ev)
                return self.send_json({"ok": True, "group": gid, "seq": seq,
                                       "head": C.head(load(gid))})
            if seq <= len(events):
                return self.send_json({"ok": True, "group": gid, "seq": seq, "duplicate": True})
            return self.send_json({"ok": False, "error": f"gap: have {len(events)}, got {seq}"}, 409)
        except Exception as e:
            return self.send_json({"ok": False, "error": f"{type(e).__name__}: {e}"}, 400)


def main():
    print(f"Commons relay · http://127.0.0.1:{PORT} · data {DATA}", flush=True)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
