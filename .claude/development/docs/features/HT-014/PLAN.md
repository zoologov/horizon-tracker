# PLAN: HT-014 — Confirm sign-out and deliver run reports

> **Status:** Approved
> **Created:** 2026-12-15

---

## Epic Description

Continue HT-014 as one feature under `ht-51k`. Preserve the four completed children
recorded in BRIEF.md. Assign five new children to the two adapter corrections, independent
verification, review and documentation. The coordinator owns the combined checks after
each wave. Production remains on the existing release during development.

## Dependency DAG

```mermaid
graph TD
    B05[BEAD-05 Horizon] --> B07[BEAD-07 Verification]
    B06[BEAD-06 Telegram] --> B07
    B07 --> B08[BEAD-08 Independent review]
    B08 --> B09[BEAD-09 Documentation]
    B09 --> G[Combined checks]
    G --> V[Owner-approved VPS validation]
    V --> PR[One pull request]
```

**Critical path:** The longer of BEAD-05 and BEAD-06 → BEAD-07 → BEAD-08 → BEAD-09 →
combined checks → authorised VPS validation → PR. The two development beads have no
dependency on each other. Confirm concurrency through `beadloom waves` before launch.

## Beads

| ID | Tracker | Name | Priority | Depends On |
|---|---|---|---|---|
| BEAD-05 | ht-zxj | Recover fresh broker confirmation without repeating Windows input | P1 | - |
| BEAD-06 | ht-2en | Recover Telegram reports after connection failures | P1 | - |
| BEAD-07 | ht-ys9 | Verify both adapters and their application contracts | P1 | 05, 06 |
| BEAD-08 | ht-e4v | Independently review confirmation and delivery safety | P1 | 07 |
| BEAD-09 | ht-rgr | Refresh specifications and operating guidance | P1 | 08 |

## Bead Details

### BEAD-05: Recover fresh broker confirmation without repeating Windows input

**Priority:** P1
**Depends on:** None
**Blocks:** BEAD-07

**What to do**

The Horizon developer owns the Playwright adapter, local HTML Access fixture, Windows
sign-out feature and its steps and integration checks. Reproduce an unreadable list after
Enter before changing the adapter. Exercise stalled navigation, expiry, delayed broker
updates, menu interception and the immediate status read. Use the two new sign-out
scenario names from PRD.md. Leave the Telegram files and shared reporting logic alone.

**Done when**
- [ ] A fresh login recovers the named desktop verdict inside the original attempt.
- [ ] Nested waits respect the shared deadline. At most one recovery login occurs and Windows receives one Enter.
- [ ] Missing evidence, a persistent session, an explicit refusal and an unrelated obstruction cannot produce a false success.
- [ ] Morning behavior, safe screenshots, initial permission controls and Cancel-only recovery remain covered. Diagnostics identify the failing phase without sensitive details.

### BEAD-06: Recover Telegram reports after connection failures

**Priority:** P1
**Depends on:** None
**Blocks:** BEAD-07

**What to do**

The Telegram developer owns the notifier, its unit tests and notification feature with
dedicated steps. Use scripted HTTPX outcomes and fake time. Reproduce both connection
failures and recovery before implementing the approved behavior. Use the three new
delivery scenario names from PRD.md. Keep the command bot and Horizon files unchanged.

**Done when**
- [ ] ConnectError and ConnectTimeout permit a single retry per method after one second. At most four submissions start, all within the shared 90-second budget.
- [ ] Every HTTPX timeout is at most 20 seconds and capped by remaining time. A successful photo ends delivery.
- [ ] Missing or refused photos and exhausted connection attempts retain text fallback. Ambiguous transmission stops further sends.
- [ ] One sanitized terminal outcome is recorded. Rendering, photo bytes, language, run result and privacy remain covered.

### BEAD-07: Verify both adapters and their application contracts

**Priority:** P1
**Depends on:** BEAD-05, BEAD-06
**Blocks:** BEAD-08

**What to do**

An independent tester verifies the combined tree, including the CLI boundary, using
the local broker and fake Telegram transport. Compare failures against the original
baseline. Add missing tests without editing production code. Repeat timing-sensitive
cases and document the environment and actual commands.

**Done when**
- [ ] Verify all five new scenarios, the existing skip and retry behavior, redaction, exit codes and no notification-driven desktop retries.
- [ ] Check slow and fast browser orderings. Verify both negative controls and the distinction between inner confirmation and a second outer attempt.
- [ ] Record the full-suite and coverage results, lint, formatting, strict typing, isolated verification and combined-tree results separately.

### BEAD-08: Independently review confirmation and delivery safety

**Priority:** P1
**Depends on:** BEAD-07
**Blocks:** BEAD-09

**What to do**

The reviewer obtains a blind brief with `beadloom review-brief`. Check the diff against
the PRD, RFC, layer boundaries and public contracts. Inspect all error and deadline exits,
including partial delivery and late dialogs. Keep product files read-only.

**Done when**
- [ ] Record a verdict and actionable findings without exposing credentials.
- [ ] Advance only on OK. Route findings through a correction, repeat verification and independent review before documentation.

### BEAD-09: Refresh specifications and operating guidance

**Priority:** P1
**Depends on:** BEAD-08
**Blocks:** Combined checks

**What to do**

The technical writer updates both adapter specifications and affected external contract
descriptions. Explain recovery, residual delivery uncertainty, safe diagnosis and the
evidence needed for a controlled VPS check. Preserve deployment and rollback boundaries.

**Done when**
- [ ] Specifications and acceptance names agree. Beadloom reports no new drift.
- [ ] The handover lists the required checks without implying a live result.

**Coordinator handover after BEAD-09**

Run the combined checks and record a checkpoint. Use the merge slot for each landing.
A separately authorised staged check must prove first-attempt confirmation and report
receipt before a PR. No merge, tag or new release is part of this plan.
