"""Master-key protection for the local vault.

Windows: DPAPI (CryptProtectData) protects the master key to the current user.
Linux/macOS: the master key is a 0600 file under the data directory.

The master key seals per-group keys at rest. It is not a replacement for a
hardware keystore; a compromised user session can still reach the running app.
"""
from __future__ import annotations

import os
import stat
import sys
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class MasterKey:
    ALG = "AES-256-GCM/master"

    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.data_dir / ("master.key.dpapi" if sys.platform == "win32" else "master.key")
        self.key = self._load()

    def _load(self) -> bytes:
        if self.path.exists():
            raw = self.path.read_bytes()
            if sys.platform == "win32":
                return _dpapi_unprotect(raw)
            return raw
        key = os.urandom(32)
        if sys.platform == "win32":
            self.path.write_bytes(_dpapi_protect(key))
        else:
            self.path.write_bytes(key)
            try:
                os.chmod(self.path, stat.S_IRUSR | stat.S_IWUSR)
            except OSError:
                pass
        return key

    def seal(self, raw: bytes, aad: str) -> dict:
        nonce = os.urandom(12)
        return {"alg": self.ALG, "nonce": _b64e(nonce),
                "ct": _b64e(AESGCM(self.key).encrypt(nonce, raw, aad.encode()))}

    def open(self, sealed: dict, aad: str) -> bytes:
        if sealed.get("alg") != self.ALG:
            raise ValueError("unsupported master-key envelope")
        return AESGCM(self.key).decrypt(_b64d(sealed["nonce"]), _b64d(sealed["ct"]), aad.encode())


def _b64e(raw: bytes) -> str:
    import base64
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _b64d(text: str) -> bytes:
    import base64
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    class _BLOB(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_byte))]

    _crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_BLOB), wintypes.LPCWSTR, ctypes.POINTER(_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_BLOB)]
    _crypt32.CryptProtectData.restype = wintypes.BOOL
    _crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_BLOB), ctypes.POINTER(wintypes.LPWSTR), ctypes.POINTER(_BLOB),
        ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_BLOB)]
    _crypt32.CryptUnprotectData.restype = wintypes.BOOL

    def _blob(raw: bytes):
        buf = ctypes.create_string_buffer(raw)
        return _BLOB(len(raw), ctypes.cast(buf, ctypes.POINTER(ctypes.c_byte))), buf

    def _dpapi_protect(raw: bytes) -> bytes:
        entropy, ekeep = _blob(b"tacops-master-v1")
        data, dkeep = _blob(raw)
        out = _BLOB()
        if not _crypt32.CryptProtectData(ctypes.byref(data), "TacOps", ctypes.byref(entropy),
                                         None, None, 0, ctypes.byref(out)):
            raise OSError(ctypes.get_last_error(), "CryptProtectData failed")
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            _kernel32.LocalFree(out.pbData)

    def _dpapi_unprotect(raw: bytes) -> bytes:
        entropy, ekeep = _blob(b"tacops-master-v1")
        data, dkeep = _blob(raw)
        out = _BLOB()
        if not _crypt32.CryptUnprotectData(ctypes.byref(data), None, ctypes.byref(entropy),
                                           None, None, 0, ctypes.byref(out)):
            raise OSError(ctypes.get_last_error(), "CryptUnprotectData failed")
        try:
            return ctypes.string_at(out.pbData, out.cbData)
        finally:
            _kernel32.LocalFree(out.pbData)
else:
    def _dpapi_protect(raw: bytes) -> bytes:
        return raw

    def _dpapi_unprotect(raw: bytes) -> bytes:
        return raw
