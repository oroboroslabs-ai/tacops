#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."

python3 -m PyInstaller --noconfirm --clean --onedir --name TacOps \
  --add-data "client:client" --hidden-import server --collect-all cryptography \
  tacops_app.py

test -x dist/TacOps/TacOps
cp LICENSE README.md PRIVACY.md SECURITY.md LICENSING.md TACOPS.md dist/TacOps/
tar -C dist -czf dist/TacOps-linux-x64.tar.gz TacOps
cd dist
sha256sum TacOps/TacOps TacOps-linux-x64.tar.gz > SHA256SUMS.txt
cat SHA256SUMS.txt
