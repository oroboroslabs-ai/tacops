# Contributing

Keep the local-first guarantee: no telemetry, no hidden remote calls, no silent
posting, and no credential collection.

1. Open an issue before a large change.
2. Run `pytest -q tests` and `node --check client/tacops.js`.
3. Keep client and server compatible with the signed-event format.
4. Do not commit `data/`, keys, tokens, build outputs, or personal information.
5. Describe user-visible changes and update `TACOPS.md` if needed.

By contributing you agree to `CLA.md`, the `GOVERNANCE.md` rules, and to credit the creator/Architect. The name and marks are reserved under `TRADEMARK.md`.
