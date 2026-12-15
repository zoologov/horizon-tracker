# CONTEXT: HT-014 — Confirm sign-out and deliver run reports

> **Status:** Approved
> **Created:** 2026-12-15
> **Last updated:** 2026-12-15

---

## Goal

Confirm a completed Windows sign-out within the same checkout attempt when fresh broker
evidence is available. Deliver the original run report across a temporary Telegram connection
failure without a second submission when the first delivery is uncertain.

## Key Constraints

- Continue parent `ht-51k`. The original BRIEF and BEAD-01 through BEAD-04 document earlier
  work. The owner approved the two-adapter extension, PRD and RFC on 2026-12-15.
- Work from main `25be313` in `features/HT-014-stability`. Keep the unmerged `cee5896` trial
  separate. The live installation runs `v1.1.6`. Distinguish these three baselines in evidence.
- Both the older trial and the published release timed out confirming sign-out. The next
  login found no session. The owner confirmed the Windows records on the dedicated host.
  The exact failing Playwright operation remains unknown.
- On the dedicated host, photo and text both failed to connect. The owner received the
  later checkout report. The dedicated bot has no observed 409 conflict. Bot polling,
  DNS settings, host routing and credentials stay outside this change.
- Preserve the public ports, application policies, skip semantics, CLI, schedule, storage
  and configuration. The one-Enter invariant applies within an attempt. Application-level
  retries retain their existing policy.
- Use isolated HTML Access fixtures and fake Telegram transports. No live login from the
  development environment. A live cycle requires separate approval, the dedicated VPS
  and external confirmation by the owner. Keep live timers, deployed code and tags intact.

## Code Standards

### Language and Environment

- Python 3.12+, uv and the locked environment. Check Python 3.12 and 3.13 in CI.
- Use synchronous Playwright with Chrome and HTTPX. Write code, documentation, tracker
  evidence and commit messages in English. Preserve the configured report language.

### Methodologies

| Methodology | Application |
|---|---|
| TDD | Record a reproducible failure first, implement the smallest correction, then refactor on green. |
| Clean Code | Give each module one named responsibility. Keep time and transport tests deterministic. |
| Architecture | CLI → infrastructure → application → domain. Domain owns ports. Keep external I/O in adapters. |

### Testing

- pytest, pytest-bdd and pytest-cov. Maintain the 80% coverage floor. Record exact exclusions.
- Keep all five new scenario names identical to the approved PRD. The initial planning
  snapshot reports the outstanding references until executable scenarios land.
- On this Mac, the sandboxed Chromium process failed at startup. Use an isolated Linux
  environment for browser checks when needed. A local fixture does not prove production behavior.

### Code Quality

- Run `uv run ruff check src/ tests/`, `uv run ruff format --check src/ tests/`,
  `uv run mypy src/` with strict settings, and the combined pytest suite.
- Reindex before Beadloom sync-check, strict lint, doctor and CI. Report each result separately.

### Restrictions

- No unjustified Any or type ignores, bare exceptions, mutable defaults, debug prints,
  breakpoints, wildcard imports, unsafe YAML, interpolated SQL or os.path.
- Keep passwords, bot tokens, chat IDs, URLs, screenshots of login, raw transport errors
  and payloads out of diagnostics. No arbitrary OK clicks, repeated Windows input during
  recovery or broker kill-session request.

## Architectural Decisions

| Date | Decision | Reason |
|---|---|---|
| 2026-12-15 | Share one monotonic post-Enter deadline across confirmation reads and at most one fresh login. | Nested waits must leave time for independent confirmation. |
| 2026-12-15 | Require a fresh named tile and a present, hidden logoff item. | A missing element or connection loss is inconclusive. |
| 2026-12-15 | Permit one retry per Telegram method for connection failures only. | A write or read failure may follow delivery. |
| 2026-12-15 | Reuse the rendered report and photo bytes. Limit all new submissions to the shared budget. | Delivery must stay independent of the Horizon outcome. |

## Related Files

- The approved [PRD](PRD.md) defines the observable outcomes. The [RFC](RFC.md) records
  both impact derivations, uncertainty and safety limits. The [plan](PLAN.md) assigns ownership.
- Resolve the two work areas with `beadloom ctx` and `beadloom why` using
  `horizon-playwright-client` and `telegram-notifier`. Follow their specifications to
  the HTML Access fixture and notifier transport tests.
- Check compatibility through `evening-checkout`, `morning-checkin`, `windowed-run`,
  `ports`, `run-report`, `horizon-portal` and `telegram-bot-api`.

### Development checkpoint

The Linux baseline reproduced a failed first confirmation. Two separate signals were
identified in the local fixture. A route change could precede replacement of the old
login form. Optional capture could also consume the time needed by the next read.
Focused tests passed after both corrections. Their ability to explain the production
timeout remains to be checked on a separately approved live run.

The first independent check found that a stale login form could be captured after a route change. The developer reproduced that risk, required positive page safety evidence and kept recovery failure screenshots private. A fixed per-read limit capped by remaining time prevents late polling from forcing an unnecessary login. The two deliberate-stall positive fixtures allow six seconds. The production deadline and all deterministic negative controls remain unchanged.

Development snapshot 105c9a6 passed 2,140 cases with three skips in isolated Linux on Chrome 159 at 98.50% total coverage. Three additional CLI checks passed separately on the same source. The owner has not approved live exercise of this candidate.

Review ht-e4v found two major issues. The first correction extends the existing recovery allowance to a lost page during either menu read or the poll wait. The other rejects duplicate Telegram fields before JSON decoding can hide a contradiction. The production timeout and public contracts stay fixed.

After corrections, 106 focused checks passed. A full Linux run reported 2,164 passed, three skipped and one late screenshot failure. Its test-only deadline was aligned with the other deliberate broker lag scenario. Four affected cases passed three consecutive times on the final fixture under Linux coverage. Production settings remain unchanged.

The independent re-review verified the page-loss and duplicate-reply controls. Its verdict was OK. Record the verification scope explicitly. The working runtime remains at v1.1.6, and a separate decision is required for real validation.

The documentation wave refreshed the adapter and external contracts and operating guidance. The final local unit, notification and CLI selection passed 1,983 tests with five skips on Darwin. Do not treat targeted validation as a single full run of the final fixture revision.

### Live check of d158cf1

The owner confirmed an initial Fullscreen modal with the standard permission sentence
ending in a period. Unlike the earlier confirmation defect, this trial never logged a
post-Enter phase. The current adapter waits for a message ID which was absent previously.
The screenshot cannot establish an element ID. The owner approved an exact initial
Fullscreen check with an optional trailing period and no dependency on that ID. Use
Cancel for other dialogs and fail safely if the overlay cannot be dismissed.

The dedicated dialog fixture reproduced the missing message ID and optional period. An open-menu regression also showed the follow-up desktop status could toggle stale controls. The corrected Docker suite on Ubuntu 24.04 passed 2,174 tests with eleven tooling skips and 98.49% coverage. The owner-confirmed screenshot establishes the wording and visible buttons. It does not establish the precise DOM structure.

Independent testing caught an overly strict spacing assumption. The recognizer now handles controls separated solely by CSS. All 13 identity checks and the full Linux suite passed. The live host did not receive this correction.

The verifier tested disabled and covered controls, CSS-only spacing, missing buttons and wrong-route handling independently. Each of the eleven Docker tooling skips passed on macOS. The final browser check remains a fixture result.

The first guard review rejected a keyboard gap and a strict wait that could fail on a hidden clone. Recheck input safety and visible dismissal, including decorative elements. The test environment remains offline.

All seven new browser regressions failed on the earlier commit. The corrected candidate passed 2,191 Linux checks with 11 tooling skips and 98.64% coverage. Verify the effect of interruption and hidden clones before re-review.

The independent tester ran seven more browser probes with a local surface. All withheld Enter on interrupted input and released their temporary handlers after completion. A local delivered key event does not establish that Windows received it.

The interruption safeguards passed their controls. Re-review found a further loss window during the post-dispatch guard read. The remaining correction must preserve all evidence requirements and allow read-only recovery only after verified page loss or navigation.

After the Enter dispatch, confirmed page loss or navigation during guard inspection can continue into read-only broker confirmation. An explicitly blocked Enter and unrelated live-page errors remain failures. The deadline and single login allowance are unchanged.

The tester verified the post-dispatch transition with sixteen independent probes. The full isolated Docker run of 951b9e2 passed 2,199 checks with 11 skips for tooling and 98.68% branch-aware coverage. All eleven tool checks passed on macOS. At this checkpoint the corrected candidate still awaited live verification.

Re-review ht-6rq found no blockers after verifying the post-dispatch page loss fix. The owner subsequently authorised a separate checkout-only trial of the correction.

The documentation handover covers the permission grant, client dismissal, post-Enter loss and broker verdict as distinct observations. The owner-approved d158cf1 live trial failed. The subsequent checkout-only trial is recorded below.

### Staged verification of b056212

The approved checkout-only trial confirmed a missing session through the fresh broker
list and the immediate status read after one route timeout. One recovery login was
sufficient. No second desktop open or outer retry occurred. The owner received the
fallback text after two photo connection errors and confirmed the checkout in
the external attendance system. The test left the installed release unchanged.

## Current Phase

- **Phase:** Completed — [v1.1.7](https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.7) shipped on 2026-12-15 after PRs #31 and #32.
- **Current bead:** ht-51k closed with all 23 children and both PR gates closed.
- **Blockers:** None. [Release verification](ACTIVE.md#release-verification-on-2026-12-15) covers the deployed commit `e421672`.
