"""File store — one folder is the whole account. No database, no cloud."""
from __future__ import annotations

import json
import os
import re
import tempfile
from pathlib import Path

SAFE = re.compile(r"^[a-zA-Z0-9_-]{2,32}$")
GID = re.compile(r"^g1_[0-9a-f]{24}$")


def _atomic(path: Path, data: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(data)
    os.replace(tmp, path)


class Store:
    def __init__(self, root: str):
        self.root = Path(root)
        self.identities = self.root / "identities"
        self.groups = self.root / "groups"
        self.identities.mkdir(parents=True, exist_ok=True)
        self.groups.mkdir(parents=True, exist_ok=True)

    # identity
    def identity_path(self, handle: str) -> Path:
        if not SAFE.match(handle):
            raise ValueError("bad handle")
        return self.identities / f"{handle}.json"

    def save_identity(self, ident: dict) -> None:
        _atomic(self.identity_path(ident["handle"]), json.dumps(ident, indent=1))

    def load_identity(self, handle: str) -> dict:
        p = self.identity_path(handle)
        if not p.exists():
            raise FileNotFoundError(handle)
        return json.loads(p.read_text(encoding="utf-8"))

    def list_identities(self) -> list[dict]:
        out = []
        for p in sorted(self.identities.glob("*.json")):
            d = json.loads(p.read_text(encoding="utf-8"))
            out.append({"handle": d["handle"], "public": d["public"], "created": d["created"]})
        return out

    # groups
    def group_dir(self, gid: str) -> Path:
        if not GID.match(gid):
            raise ValueError("bad group id")
        return self.groups / gid

    def group_path(self, gid: str) -> Path:
        return self.group_dir(gid) / "group.json"

    def log_path(self, gid: str) -> Path:
        return self.group_dir(gid) / "log.jsonl"

    def save_group(self, group: dict) -> None:
        _atomic(self.group_path(group["id"]), json.dumps(group, indent=1))

    def load_group(self, gid: str) -> dict:
        p = self.group_path(gid)
        if not p.exists():
            raise FileNotFoundError(gid)
        return json.loads(p.read_text(encoding="utf-8"))

    # vault (kept outside the signed group bundle)
    def vault_path(self, gid: str) -> Path:
        return self.group_dir(gid) / "vault.json"

    def save_vault(self, gid: str, vault: dict) -> None:
        _atomic(self.vault_path(gid), json.dumps(vault, indent=1))

    def load_vault(self, gid: str) -> dict:
        p = self.vault_path(gid)
        if not p.exists():
            return {}
        return json.loads(p.read_text(encoding="utf-8"))

    def append_event(self, gid: str, ev: dict) -> None:
        self.group_dir(gid).mkdir(parents=True, exist_ok=True)
        with open(self.log_path(gid), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")

    def load_events(self, gid: str) -> list[dict]:
        p = self.log_path(gid)
        if not p.exists():
            return []
        return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]

    def rewrite_log(self, gid: str, events: list[dict]) -> None:
        _atomic(self.log_path(gid), "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events))

    def list_groups(self) -> list[dict]:
        out = []
        for p in sorted(self.groups.glob("g1_*/group.json")):
            out.append(json.loads(p.read_text(encoding="utf-8")))
        return out

    def delete_group(self, gid: str) -> None:
        import shutil
        shutil.rmtree(self.group_dir(gid), ignore_errors=True)
