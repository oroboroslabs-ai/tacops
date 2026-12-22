import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from commons.keystore import MasterKey


def test_master_key_seal_roundtrip(tmp_path):
    mk = MasterKey(tmp_path)
    raw = os.urandom(32)
    sealed = mk.seal(raw, "vault:g1_test:1")
    assert mk.open(sealed, "vault:g1_test:1") == raw


def test_master_key_reloads(tmp_path):
    mk = MasterKey(tmp_path)
    raw = os.urandom(32)
    sealed = mk.seal(raw, "aad")
    mk2 = MasterKey(tmp_path)
    assert mk2.open(sealed, "aad") == raw


def test_master_key_wrong_aad_fails(tmp_path):
    mk = MasterKey(tmp_path)
    sealed = mk.seal(os.urandom(32), "aad-1")
    try:
        mk.open(sealed, "aad-2")
    except Exception:
        return
    raise AssertionError("wrong AAD was accepted")
