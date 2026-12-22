"""End-to-end demo: identity → group → posts → join → relay → fork → verify."""
from __future__ import annotations

import json
import urllib.request

BASE = "http://127.0.0.1:8898"
RELAY = "http://127.0.0.1:8899"
lines = []


def call(method, path, body=None, base=BASE):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(base + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())


def say(s=""):
    print(s, flush=True)
    lines.append(s)


say("COMMONS — end-to-end run")
alice = call("POST", "/api/identity", {"handle": "alice"})["identity"]
bob = call("POST", "/api/identity", {"handle": "bob"})["identity"]
say(f"identities: alice={alice['public'][:12]}…  bob={bob['public'][:12]}…")

g = call("POST", "/api/groups", {"handle": "alice", "name": "the commons",
                                 "policy": {"join": "open", "banned": ["spam"]}})["group"]
say(f"group: {g['name']}  id={g['id']}  policy={json.dumps(g['policy'])}")

for text in ["first post: the group owns its rules.",
             "second post: the fork is the appeals court."]:
    r = call("POST", f"/api/groups/{g['id']}/post", {"handle": "alice", "text": text})
    say(f"post seq={r['seq']} head={r['head'][:16]}…")

try:
    call("POST", f"/api/groups/{g['id']}/post", {"handle": "bob", "text": "intruder"})
    say("ERROR: non-member post accepted")
except Exception as e:
    say(f"policy rejected non-member post: {e}")

j = call("POST", f"/api/groups/{g['id']}/join", {"handle": "bob"})
say(f"bob joined seq={j['seq']}")
call("POST", f"/api/groups/{g['id']}/post", {"handle": "bob", "text": "bob here, reading the chain."})

try:
    call("POST", f"/api/groups/{g['id']}/post", {"handle": "bob", "text": "buy spam now"})
    say("ERROR: banned term accepted")
except Exception as e:
    say(f"policy rejected banned term: {e}")

pub = call("POST", f"/api/groups/{g['id']}/relay/publish", {"relay": RELAY})
say(f"relay publish: {pub['published']}/{pub['total']} events")
sync = call("POST", f"/api/groups/{g['id']}/relay/sync", {"relay": RELAY})
say(f"relay sync: {sync['status']}  head={str(sync.get('head'))[:16]}…")

fork = call("POST", f"/api/groups/{g['id']}/fork",
            {"handle": "alice", "name": "the commons (fork)",
             "policy": {"banned": ["spam", "ads"]}})
say(f"fork: {fork['group']['id']}  from={fork['forked_from']}  point={str(fork['fork_point'])[:16]}…")

state = call("GET", f"/api/groups/{g['id']}")
say(f"original: seq={len(state['events'])}  members={len(state['members'])}  "
    f"verified={state['verify']['ok']}  head={str(state['head'])[:16]}…")
fstate = call("GET", f"/api/groups/{fork['group']['id']}")
say(f"fork:     seq={len(fstate['events'])}  members={len(fstate['members'])}  "
    f"verified={fstate['verify']['ok']}  head={str(fstate['head'])[:16]}…")

# tamper check in-process (the file is not edited; we prove the chain rejects it)
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from commons import core as C

ev = state["events"]
bad = json.loads(json.dumps(ev))
bad[1]["payload"]["text"] = "rewritten history"
ok, why = C.chain_ok(bad, g["id"])
say(f"tamper test: verified={ok}  reason={why}")

say("")
say("RESULT: group-decentralized, signed, forkable, relay-carried, client-enforced.")

Path("data").mkdir(exist_ok=True)
Path("data/DEMO-RUN.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\nsaved data/DEMO-RUN.txt")
