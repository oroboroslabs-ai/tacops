# COMMONS ONE — real-world project plan
**Date:** 2026-12-19 · **Base:** Commons prototype (`group-social`) + Fable One
**Decision requested:** plan now, build in gated slices — not a big-bang build.

---

## 1. Recommendation (up front)
Build **one vertical slice for one real community**, then let demand pull the product. Do not build the
full phone + PC + commander + paid-update platform before a single group is using the prototype daily.
The plan below puts a **paid pilot at week 12–14**, a **first paying cohort at month 6**, and keeps the
cash cost under ~$25k if founder-built (≈$100k+ if outsourced).

**Why this order:** the protocol, UI and model already exist; the unknowns are adoption, support load,
and legal posture — none of which code can answer. One community answers all three in six weeks.

---

## 2. What exists now (catalogue)

| Asset | State | Evidence |
|---|---|---|
| **Commons protocol** | working | signed events, hash chain, policy, fork, export; 14 tests |
| **Commons client** | working | groups, chat, wire, solo, spadial; Civic Glass |
| **P2P page** | implemented | manual offer/answer, data channel, mic, pan; pair-test pending |
| **Relay** | working | store-and-forward, no authority |
| **Fable One** | installed | 9.8 GB local model; modelfiles for one/fable/sonnet/noir |
| **Agent endpoint** | added, not live | `/api/agent/draft` (proposal-only); needs restart + test |
| **PWA manifest** | file added | `client/manifest.webmanifest`; route + service worker pending |
| **Update/licence** | design only | signed-manifest + offline entitlement design in the product memo |
| **Security base** | strong | Mythos audit 41/26; envelopes, gates, ledger; receipts 14/14 |
| **Evidence/lineage** | complete | V3 report, artifact register, receipts, timestamps |
| **Brand** | chosen | Civic Glass palette, measured contrast |

**Prototype gaps:** localhost only; keys unencrypted at rest; no packaging; no mobile build; no update
channel; no moderation tooling; no support docs; no legal entity or policies.

---

## 3. Product definition (for the pilot)
**User:** a group of 20–150 people who already coordinate somewhere else (makerspace, reading group,
small co-op, research pod) and are tired of a platform owning their space.
**Job:** own the group's space, rules and history; keep chat, news and an assistant in one place;
leave with the data.
**Non-goals (v1):** global discovery, ads, token, app-store IAP, frontier model resale, media blobs,
public federation.

---

## 4. Workstreams (7)

| # | Workstream | v1 deliverable |
|---|---|---|
| W1 | **Protocol hardening** | event v1 frozen; test vectors; migration policy; rate limits |
| W2 | **App** | PWA installable (phone + desktop) + Tauri desktop build; offline shell |
| W3 | **Commander** | Fable One proposals: draft, summarize, actions; approval UI; offline fallback |
| W4 | **Transport** | own relay deployment; QR pairing; L1/L2/L3 routing policy |
| W5 | **Licensing/updates** | signed release manifest; offline entitlement; renewal flow; security channel |
| W6 | **Security/privacy** | threat model; key-at-rest; external review; dependency pinning |
| W7 | **GTM/support/legal** | entity, ToS/privacy/UGC policy; docs; onboarding; pricing page |

---

## 5. Phases, gates, timeline

### Phase 0 — Slice 0 (weeks 1–2)
Finish the demo-grade vertical: agent proposals live, PWA installable, entitlement verifier, one-click
desktop build, test vectors, 5 external dogfooders.
**Gate A:** 5 people outside the build install it, create a group, post, accept one Fable draft, and
verify the chain; zero critical security findings.

### Phase 1 — Pilot (weeks 3–8)
One real community (50–150). Own relay. Phone PWA + desktop installer. Support docs. Weekly fixes.
**Gate B:** 30-day retention ≥40%; ≥60% of members post at least once; <5 support tickets/week;
100% chain verification; no data loss.

### Phase 2 — Paid updates (weeks 9–14)
Licence + update channel; renewal page; quarterly feature cadence; security-patch channel; second and
third communities; basic moderation tooling.
**Gate C:** 100 paying users **or** 3 active communities; update adoption ≥60% within 60 days;
gross margin positive after relay costs.

### Phase 3 — Scale (months 4–6)
Commander pairing phone↔PC; voice polish; mobile packaging (Capacitor) if PWA limits bite; audit #2;
partner/community programme; 1,000 users.

```
W1-2   W3-8        W9-14            M4-6
Slice0 → Pilot  →  Paid updates  → Scale
Gate A   Gate B     Gate C          1,000 users
```

---

## 6. Team and cost

**Lean team (founder-built):** Architect (product/protocol), 1 app engineer, 1 design/community,
1 part-time ops/support; contract legal and security.

| Line | Estimate (label: estimate) |
|---|---|
| Legal: entity, ToS/privacy, UGC policy | $3–8k |
| External security review | $5–15k |
| Design/brand polish | $2–5k |
| Relay VPS + storage + CI | $50–150/mo |
| Domains, signing, dev accounts | $500/yr |
| Contingency 20% | — |
| **Founder-built cash** | **≈$12–25k** |
| Outsourced build (3 months) | **≈$80–150k** |

**Time:** 12–14 weeks to paid pilot; ~6 months to 1,000 users. Monthly patches, **quarterly features** —
monthly features will burn the team before the first renewal.

---

## 7. Licensing and updates (the business, concretely)
- **Entitlement:** Ed25519-signed file bound to device key: `{license_id, device, product, tier,
  updates_until, protocol_min, issued}`; verified offline.
- **Release manifest:** signed `{build, version, protocol, sha256, notes, min_updates_until}`.
- **After the window:** app works; updates paused; **security patches free forever**; new groups may
  require a newer protocol (natural obsolescence, not a kill switch).
- **Price:** $19/yr individual; $49/yr group steward (25 members); free for students/self-host.
- **No DRM.** Value = next release + relay + commander + support. Piracy is cheaper to ignore than to
  fight; a patched client cannot join the next protocol anyway.

---

## 8. Legal / compliance checklist
Entity and bank · ToS, privacy, UGC and lawful-use policy · encryption export self-classification ·
GDPR/DSAR path (export/delete is already a feature) · CSAM reporting posture · trademark and licence
text · contractor IP assignment · security disclosure policy · data-retention (none by default).

---

## 9. GTM (community-led, not growth-hacked)
- One landing page: "Your group. Your rules. Your keys." + 90-second demo + PWA install.
- Recruit 3 anchor communities by hand (makerspace, reading group, co-op).
- "Bring your group" onboarding: import a member list (CSV), invite links, first-week checklist.
- Publish the protocol + threat model; trust is the funnel.
- Metrics: activation (group + 3 posts + 2 members), W4 retention, update adoption, support load.

---

## 10. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Protocol fragmentation | frozen v1, migration policy, security channel free |
| Abuse / illegal content | client policy + exit; no hosting; reporting posture; age gate |
| Key loss | recovery design in Phase 2 (guardians); docs in Phase 1 |
| Model quality/cost | one SKU, local inference, proposals only; BYOK later |
| Founder bandwidth | gated scope; monthly patch, quarterly feature; say no to stores |
| App-store rejection | stay PWA/direct; native only if metrics demand it |
| Competitor (Nostr/Matrix) | governance + UX wedge, not plumbing |
| Update piracy | irrelevant; protocol version is the real gate |

---

## 11. Next 10 tasks (start of Phase 0)
1. Finish `/api/agent/draft` (restart, test with Fable One, UI approval card). *(code added)*
2. Service worker + routes + install prompt; verify PWA install on Android and desktop.
3. Tauri v2 shell around the local server; signed installer; autostart/tray.
4. Entitlement + release-manifest verifier (`license.py`) with tests and a sample.
5. Test vectors for event v1; freeze protocol; write migration policy.
6. Key-at-rest passphrase (or OS keychain) + backup/restore flow.
7. One relay deployment with monitoring; QR pairing.
8. Support docs: install, first group, invite, backup, update, leave.
9. Five external dogfooders; record every failure; fix weekly.
10. Legal kickoff: entity, ToS/privacy/UGC draft, encryption classification.

---

## 12. Decision
**Plan: yes. Build: Slice 0 only, now.** It is two weeks of work and it produces the demo that recruits
the first community. Everything after that is pulled by that community, not pushed by us.

If you want, the next action is to finish Slice 0 in this workspace and catalogue it — the plan above
is the boundary for that work.
