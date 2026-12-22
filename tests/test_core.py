import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from commons import core as C


def ident(handle="a"):
    return C.keygen(handle)


def make():
    a = ident("alice")
    g, log = C.new_group("test commons", a)
    return a, g, log


def test_keygen_sign_verify():
    a = ident()
    body = {"x": 1}
    sig = C.sign(a, body)
    assert C.verify_sig(a["public"], body, sig)
    assert not C.verify_sig(a["public"], {"x": 2}, sig)


def test_chain_ok_and_tamper():
    a, g, log = make()
    log.append(C.append(a, g, log, "post", {"text": "hello"}))
    ok, why = C.chain_ok(log, g["id"])
    assert ok, why
    log[1]["payload"]["text"] = "changed"
    ok, why = C.chain_ok(log, g["id"])
    assert not ok


def test_seq_gap_detected():
    a, g, log = make()
    log.append(C.append(a, g, log, "post", {"text": "one"}))
    bad = [log[0], log[1]]
    bad[1] = dict(bad[1]); bad[1]["seq"] = 3
    ok, why = C.chain_ok(bad, g["id"])
    assert not ok and "out of order" in why


def test_prev_mismatch_detected():
    a, g, log = make()
    log.append(C.append(a, g, log, "post", {"text": "one"}))
    log.append(C.append(a, g, log, "post", {"text": "two"}))
    log[2] = dict(log[2]); log[2]["prev"] = "0" * 64
    ok, why = C.chain_ok(log, g["id"])
    assert not ok and "prev" in why


def test_policy_member_only_post():
    a, g, log = make()
    b = ident("bob")
    ev = C.append(b, g, log, "post", {"text": "intruder"})
    ok, why = C.check_policy(g, ev, log)
    assert not ok and "member" in why


def test_policy_banned_and_length():
    a, g, log = make()
    g_ban = {**g, "policy": {**g["policy"], "banned": ["spam"], "max_len": 30}}
    ok, why = C.check_policy(g_ban, C.append(a, g_ban, log, "post", {"text": "this is spam"}), log)
    assert not ok and "banned" in why
    g_len = {**g, "policy": {**g["policy"], "max_len": 10}}
    ok, why = C.check_policy(g_len, C.append(a, g_len, log, "post", {"text": "x" * 11}), log)
    assert not ok and "long" in why


def test_join_open_and_invite():
    a, g, log = make()
    b = ident("bob")
    ev = C.append(b, g, log, "join", {})
    ok, why = C.check_policy(g, ev, log)
    assert ok, why

    g2, log2 = C.new_group("closed", a, {"join": "invite"})
    ev2 = C.append(b, g2, log2, "join", {})
    ok, why = C.check_policy(g2, ev2, log2)
    assert not ok and "invite" in why

    inv = C.make_invite(g2, a, b["public"], 60)
    ev3 = C.append(b, g2, log2, "join", inv)
    ok, why = C.check_policy(g2, ev3, log2)
    assert ok, why


def test_rule_creator_only():
    a, g, log = make()
    b = ident("bob")
    log.append(C.append(b, g, log, "join", {}))
    ev = C.append(b, g, log, "rule", {"policy": {"banned": ["x"]}})
    ok, why = C.check_policy(g, ev, log)
    assert not ok and "creator" in why


def test_fork_and_export_import():
    a, g, log = make()
    log.append(C.append(a, g, log, "post", {"text": "before fork"}))
    ng, nlog = C.fork(g, log, a, "forked commons")
    assert ng["forked_from"] == g["id"]
    assert ng["fork_point"] == C.head(log)
    ok, why = C.chain_ok(nlog, ng["id"])
    assert ok, why
    bundle = C.export_bundle(ng, nlog)
    g2, log2 = C.import_bundle(bundle)
    assert g2["id"] == ng["id"] and len(log2) == len(nlog)


def test_merge_extension_and_fork():
    a, g, log = make()
    log.append(C.append(a, g, log, "post", {"text": "one"}))
    remote = log + [C.append(a, g, log, "post", {"text": "two"})]
    merged, status = C.merge(log, remote)
    assert status == "extended" and len(merged) == 3
    other = [dict(log[0]), C.append(a, g, log, "post", {"text": "different"})]
    merged, status = C.merge(log, other)
    assert status.startswith("fork")


def test_membership_tracks_join_and_leave():
    a, g, log = make()
    b = ident("bob")
    log.append(C.append(b, g, log, "join", {}))
    assert b["public"] in C.members(log)
    log.append(C.append(b, g, log, "leave", {}))
    assert b["public"] not in C.members(log)


def test_solo_entry_signed_and_private():
    a = ident("alice")
    e = C.solo_entry(a, "private thought")
    assert C.verify_solo(e)
    e2 = dict(e); e2["text"] = "tampered"
    assert not C.verify_solo(e2)


RSS = """<?xml version="1.0"?><rss version="2.0"><channel><title>Wire</title>
<item><title>First headline</title><link>https://example.org/a</link>
<description>A summary</description><pubDate>Mon, 01 Jan 2026 00:00:00 GMT</pubDate></item>
</channel></rss>"""

ATOM = """<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom"><title>Atom Wire</title>
<entry><title>Atom item</title><link href="https://example.org/b"/><updated>2026-01-01T00:00:00Z</updated>
<summary>Atom summary</summary></entry></feed>"""


def test_parse_feed_rss_and_atom():
    r = C.parse_feed(RSS)
    assert r["title"] == "Wire" and r["items"][0]["title"] == "First headline"
    a = C.parse_feed(ATOM)
    assert a["title"] == "Atom Wire" and a["items"][0]["link"].endswith("/b")


def test_build_spadial():
    a, g, log = make()
    b = ident("bob")
    log.append(C.append(b, g, log, "join", {}))
    ng, nlog = C.fork(g, log, a, "fork")
    s = C.build_spadial([g, ng], {g["id"]: log, ng["id"]: nlog})
    assert sum(1 for n in s["nodes"] if n["type"] == "group") == 2
    assert any(e["kind"] == "fork" for e in s["edges"])
    assert sum(1 for n in s["nodes"] if n["type"] == "member") >= 2
