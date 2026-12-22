"""TacOps desktop launcher — starts the local server and opens the dashboard."""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

BASE = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
sys.path.insert(0, str(BASE))

if sys.platform == "win32":
    DATA = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TacOps"
else:
    DATA = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "tacops"

DATA.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("COMMONS_DATA", str(DATA))
os.environ.setdefault("COMMONS_HOST", "127.0.0.1")


def free_port(start: int = 8898) -> int:
    for port in range(start, start + 30):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise RuntimeError("no free local port")


PORT = int(os.environ.get("TACOPS_PORT") or free_port())
os.environ["COMMONS_PORT"] = str(PORT)

import server  # noqa: E402

log_path = DATA / "tacops.log"


def run_server():
    try:
        server.main()
    except Exception as exc:  # keep the desktop shell alive for a readable log
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} server error: {exc!r}\n")


threading.Thread(target=run_server, daemon=True, name="tacops-server").start()

url = f"http://127.0.0.1:{PORT}/tacops"
for _ in range(80):
    try:
        with socket.create_connection(("127.0.0.1", PORT), timeout=0.25):
            break
    except OSError:
        time.sleep(0.1)

with open(log_path, "a", encoding="utf-8") as fh:
    fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} listening on {url}\n")

if os.environ.get("TACOPS_NO_BROWSER") != "1":
    webbrowser.open(url)

try:
    while True:
        time.sleep(3600)
except KeyboardInterrupt:
    pass
