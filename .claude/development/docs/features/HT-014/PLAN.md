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
    B08 --> B10[BEAD-10 Horizon correction]
    B08 --> B11[BEAD-11 Telegram correction]
    B10 --> B12[BEAD-12 Verification]
    B11 --> B12
    B12 --> B13[BEAD-13 Re-review]
    B13 --> B09[BEAD-09 Documentation]
    B09 --> B14[BEAD-14 Fullscreen correction]
    B14 --> B15[BEAD-15 Verification]
    B15 --> B16[BEAD-16 Review]
    B16 --> B18[BEAD-18 Input and dismissal]
    B18 --> B19[BEAD-19 Verification]
    B19 --> B20[BEAD-20 Re-review]
    B20 --> B21[BEAD-21 Post-dispatch recovery]
    B21 --> B22[BEAD-22 Verification]
    B22 --> B23[BEAD-23 Re-review]
    B23 --> B17[BEAD-17 Documentation]
    B17 --> G[Combined checks]
    G --> V[Owner-approved VPS validation]
    V --> PR[One pull request]
```

**Critical path:** The longer of BEAD-05 and BEAD-06 → BEAD-07 → BEAD-08 → BEAD-10 and BEAD-11 → BEAD-12 → BEAD-13 → BEAD-09 → BEAD-14 → BEAD-15 → BEAD-16 → BEAD-18 → BEAD-19 → BEAD-20 → BEAD-21 → BEAD-22 → BEAD-23 → BEAD-17 →
combined checks → authorised VPS validation → PR. The two development beads have no
dependency on each other. Confirm concurrency through `beadloom waves` before launch.

## Beads

| ID | Tracker | Name | Priority | Depends On |
|---|---|---|---|---|
| BEAD-05 | ht-zxj | Recover fresh broker confirmation without repeating Windows input | P1 | - |
| BEAD-06 | ht-2en | Recover Telegram reports after connection failures | P1 | - |
| BEAD-07 | ht-ys9 | Verify both adapters and their application contracts | P1 | 05, 06 |
| BEAD-08 | ht-e4v | Independently review confirmation and delivery safety | P1 | 07 |
| BEAD-09 | ht-rgr | Refresh specifications and operating guidance | P1 | 08, 13 |
| BEAD-10 | ht-6dq | Recover page loss across all confirmation reads | P1 | 08 |
| BEAD-11 | ht-bik | Reject ambiguous repeated delivery fields | P1 | 08 |
| BEAD-12 | ht-5d3 | Verify the corrections together | P1 | 10, 11 |
| BEAD-13 | ht-e30 | Independently review the corrections | P1 | 12 |
| BEAD-14 | ht-6ey | Recognise the initial Fullscreen permission without a message ID | P1 | 09 |
| BEAD-15 | ht-dr9 | Check identity, timing, dismissal and retained focus | P1 | 14 |
| BEAD-16 | ht-dua | Review the initial grant and input safety | P1 | 15 |
| BEAD-17 | ht-5u2 | Document the observed blocker and revised handling | P1 | 16, 20, 23 |
| BEAD-18 | ht-3hw | Guard interrupted command input and dialog dismissal | P1 | 16 |
| BEAD-19 | ht-7xb | Independently test late overlays, clones and decoration | P1 | 18 |
| BEAD-20 | ht-fpl | Re-review input and dismissal | P1 | 19 |
| BEAD-21 | ht-x4o | Handle post-dispatch page loss during the evidence check | P1 | 20 |
| BEAD-22 | ht-dik | Check loss, navigation, obstruction and refusal | P1 | 21 |
| BEAD-23 | ht-6rq | Verify continued read-only recovery | P1 | 22 |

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
**Depends on:** BEAD-08, BEAD-13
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

## Review correction loop

The 2026-12-15 review activated the correction loop in BEAD-08. The original four
historical tasks remain closed. The two additional developer tasks run independently.

### BEAD-10: Recover page loss during confirmation

**Priority:** P1
**Depends on:** BEAD-08
**Blocks:** BEAD-12

**What to do**

Cover a lost context while reading the named item, during the immediate status read
and while waiting for a subsequent poll. Preserve explicit refusals and time limits.

**Done when**
- [ ] Controlled loss tests permit at most one fresh login with no more Windows input.
- [ ] A second loss or unrelated obstruction leaves the verdict unconfirmed.

### BEAD-11: Reject ambiguous repeated delivery fields

**Priority:** P1
**Depends on:** BEAD-08
**Blocks:** BEAD-12

**What to do**

Reject repeated delivery flags before ordinary JSON parsing can discard contradictory values.

**Done when**
- [ ] Both conflicting orders stop after one POST and yield an uncertain terminal outcome.

### BEAD-12: Verify the corrections together

**Priority:** P1
**Depends on:** BEAD-10, BEAD-11
**Blocks:** BEAD-13

**What to do**

Repeat the two regressions and the adjacent safety checks on the combined tree.

**Done when**
- [ ] Record independent reproduction, validation results and any test environment limits.

### BEAD-13: Review the corrections

**Priority:** P1
**Depends on:** BEAD-12
**Blocks:** BEAD-09

**What to do**

Review the combined changes again against the approved requirements and both findings.

**Done when**
- [ ] An independent OK verdict unblocks documentation.

## Fullscreen correction after the first staged run

### BEAD-14: Recognise the owner-confirmed permission

Reproduce the initial offer without a message ID and with the exact title and permission
sentence. Handle both punctuation forms. Require unambiguous visible controls from the
same dialog at grant time. Unknown offers may only be cancelled. Never issue Windows
input through a visible or unresolved overlay. Keep the shared confirmation deadline.

### BEAD-15: Verify identity and timing

Use local fixtures for missing, hidden, late, duplicate, replaced and unexpected dialogs.
Prove at most one grant, no late or morning grants, and no duplicate input. Verify both
the unit test room and an isolated browser, including the previous confirmation controls.

### BEAD-16: Review safety

Require an independent review of initial permission scope, data exposure, deadlines
and the unchanged morning and confirmation paths before documentation.

### BEAD-17: Update guidance

Record the actual policy and remaining verification limits. Rerun all gates and obtain
new operator approval for any real cycle. A failed staged run blocks publication.

## Safety corrections from the Fullscreen review

### BEAD-18: Guard command input and visible dismissal

Recover focus only before starting input. Withhold Enter on any ambiguous or interrupted
command. Exercise an overlay after selection and during typing. Verify dismissal with
hidden controls still mounted. A decorative SVG must not break modal matching.

### BEAD-19: Verify the correction

Test timing and focus independently, including the no-Enter invariant after interruption,
ambiguous visible controls, hidden duplicates and decorated prompts. Keep the verified
approval policy and runtime budgets.

### BEAD-20: Repeat independent review

Review both blockers and the decorative element case before unblocking documentation.

## Post-dispatch review correction

The second review found a race during inspection of the guard after Enter. BEAD-21
must distinguish confirmed page loss or navigation from actual refusal and unrelated
errors. Keep all required evidence, the original deadline and login quota. BEAD-22
tests each outcome and verifies at most one Enter without additional Windows actions.
BEAD-23 repeats independent review before the writer can proceed.
