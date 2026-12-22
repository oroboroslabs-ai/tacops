# Publishing TacOps

## 1. Clean the source

Remove or ignore:

```
data/                 local identities, posts, vaults, logs
dist/ build/          build output
.venv-build/          local build environment
.env*                 secrets
*.commons.json        exported groups
```

`.gitignore` covers these. Verify with:

```powershell
git status --short
```

## 2. Licence

`LICENSE` is AGPL-3.0-only. `NOTICE`, `COPYRIGHT`, `LICENSING.md`, `CLA.md`, and
`TRADEMARK.md` complete the notice. Do not describe the project as “open source”
under a noncommercial licence; AGPL is the OSI open-source path used here.

## 3. Build the artifacts

Windows:

```powershell
python -m pip install -r requirements.txt -r requirements-build.txt
.\packaging\windows\build.ps1
```

Linux:

```bash
python3 -m pip install -r requirements.txt -r requirements-build.txt
./packaging/linux/build.sh
```

Outputs:

```
dist/TacOps-windows-x64.zip
dist/TacOps-linux-x64.tar.gz
dist/SHA256SUMS.txt
```

## 4. Sign and scan

Use an OV/EV code-signing certificate, timestamp, and verify:

```powershell
signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a .\TacOps.exe
signtool sign /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 /a .\TacOps-windows-x64.zip
signtool verify /pa /v .\TacOps.exe
```

Sign the installer/portable and the checksum file. Submit the artifacts to
VirusTotal and Microsoft Security Intelligence, then publish the scan links.

## 5. Git and GitHub

```powershell
git init
git add .
git commit -m "TacOps 0.1.0"
git branch -M main
gh repo create oroboroslabs-ai/tacops --public --source=. --remote=origin --push
```

For GitHub Pages, serve `docs/` only; the application itself needs the local
server or the packaged EXE.

## 6. Release

```powershell
git tag v0.1.0
git push origin v0.1.0
```

The workflow builds Windows and Linux artifacts on the tag. Signing is a local or
CI step that requires the certificate secrets; do not commit certificates or
passwords.

## 7. Protect the branch

After the first CI run:

```powershell
gh api --method PUT repos/oroboroslabs-ai/tacops/branches/master/protection `
  -f required_status_checks='{"strict":true,"contexts":["test"]}' `
  -f enforce_admins=true `
  -f required_pull_request_reviews='{"required_approving_review_count":1,"dismiss_stale_reviews":true}' `
  -f restrictions=null -f allow_force_pushes=false -f allow_deletions=false
```

## 8. Do not publish yet

- `data/` is test data; remove it from the release.
- OAuth callback/token exchange is not wired.
- Unsigned EXEs will trigger SmartScreen.
- Claude Desktop and TotalControl are separate releases; do not include patched
  third-party binaries here.
