# Governance

TacOps is an open-source project with a **maintainer-led** model.

## Roles

- **Creator / Architect** — originator of TacOps; final decision on direction, naming, visual identity, and canonical releases.
- **Maintainers** — review and merge contributions, protect the local-first guarantee, cut releases.
- **Contributors** — submit issues, tests, documentation, connectors, accessibility, packaging, and fixes under the CLA.

## Rules

1. **Local-first is non-negotiable.** No telemetry, silent posting, credential collection, or hidden remote data flow.
2. **The group model is the product.** Proposals that weaken encryption, group ownership, or user control require maintainer approval.
3. **Canonical releases** are cut by maintainers from the official repository. Forks are welcome but must not imply endorsement.
4. **One approval and green CI** are required for changes to `master`; force pushes and branch deletion are disabled.
5. **Names and marks** stay with the project. See `TRADEMARK.md`.
6. **Security reports** follow `SECURITY.md`, never a public exploit issue.

## Contribution flow

1. Open an issue describing the change.
2. Sign the CLA in the pull request (`CLA.md`).
3. Add tests and update the manual.
4. Keep the diff focused; describe user-visible impact.
5. A maintainer reviews and merges.

The goal is assistance without loss of control: the community can improve TacOps, while the canonical app remains true to its form.
