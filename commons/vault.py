"""Hypercube group vault — X25519 key exchange with a four-layer HKDF schedule.

The group key is exchanged to each member's X25519 public key. The four HKDF
layers are the local "hypercube" key schedule; AES-256-GCM wraps the group key.
This is a local-first prototype: the server holds the group key so it can wrap
it for new members, and private keys live in the local data folder.
"""
from __future__ import annotations

import base64
import hashlib
import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

V = 1
ALG = "X25519/HKDF-SHA256x4/AES-256-GCM"
LAYERS = 4
SALT = b"oroboros-hypercube-v1"


def b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def b64d(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def keypair() -> dict:
    priv = X25519PrivateKey.generate()
    return {"private": b64e(priv.private_bytes_raw()),
            "public": b64e(priv.public_key().public_bytes_raw())}


def fingerprint(key: bytes) -> str:
    return hashlib.sha256(key).hexdigest()[:32]


def _schedule(shared: bytes) -> bytes:
    material = shared
    for n in range(1, LAYERS + 1):
        material = HKDF(algorithm=hashes.SHA256(), length=32, salt=SALT,
                        info=f"hypercube/group-key/layer-{n}".encode()).derive(material)
    return material


def wrap_key(recipient_pub: str, group_key: bytes, aad: str) -> dict:
    eph = X25519PrivateKey.generate()
    shared = eph.exchange(X25519PublicKey.from_public_bytes(b64d(recipient_pub)))
    key = _schedule(shared)
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, group_key, aad.encode())
    return {"alg": ALG, "epk": b64e(eph.public_key().public_bytes_raw()),
            "nonce": b64e(nonce), "ct": b64e(ct)}


def unwrap_key(recipient_priv: str, wrapped: dict, aad: str) -> bytes:
    if wrapped.get("alg") != ALG:
        raise ValueError("unsupported wrap algorithm")
    priv = X25519PrivateKey.from_private_bytes(b64d(recipient_priv))
    shared = priv.exchange(X25519PublicKey.from_public_bytes(b64d(wrapped["epk"])))
    key = _schedule(shared)
    return AESGCM(key).decrypt(b64d(wrapped["nonce"]), b64d(wrapped["ct"]), aad.encode())


def seal(key: bytes, plaintext: bytes, aad: str) -> dict:
    nonce = os.urandom(12)
    return {"alg": ALG, "nonce": b64e(nonce),
            "ct": b64e(AESGCM(key).encrypt(nonce, plaintext, aad.encode()))}


def open_sealed(key: bytes, sealed: dict, aad: str) -> bytes:
    return AESGCM(key).decrypt(b64d(sealed["nonce"]), b64d(sealed["ct"]), aad.encode())
