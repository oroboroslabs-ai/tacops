import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from commons import vault as V


def test_keypair_and_fingerprint():
    a = V.keypair()
    b = V.keypair()
    assert a["public"] != b["public"]
    key = b"\x01" * 32
    assert V.fingerprint(key) == V.fingerprint(key)
    assert len(V.fingerprint(key)) == 32


def test_wrap_unwrap_group_key():
    alice = V.keypair()
    group_key = b"\x42" * 32
    wrapped = V.wrap_key(alice["public"], group_key, "g1_test")
    assert V.unwrap_key(alice["private"], wrapped, "g1_test") == group_key


def test_wrap_rejects_other_member():
    alice = V.keypair()
    bob = V.keypair()
    group_key = b"\x24" * 32
    wrapped = V.wrap_key(alice["public"], group_key, "g1_test")
    try:
        V.unwrap_key(bob["private"], wrapped, "g1_test")
    except Exception:
        return
    raise AssertionError("wrong member unwrapped the group key")


def test_seal_open_roundtrip_and_aad():
    key = b"\x11" * 32
    sealed = V.seal(key, b"hello group", "g1_test:3")
    assert V.open_sealed(key, sealed, "g1_test:3") == b"hello group"
    try:
        V.open_sealed(key, sealed, "g1_test:4")
    except Exception:
        return
    raise AssertionError("AAD mismatch was accepted")
