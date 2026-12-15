# ACTIVE: HT-014 — Confirm sign-out and deliver run reports

> **Last updated:** 2026-12-15
> **Phase:** Completed — released as v1.1.7 on 2026-12-15

---

## Current Bead

**Bead:** ht-51k — closed with all 23 child tasks complete
**Goal:** Recover a fresh sign-out verdict and retry safe report deliveries.
**Done when:** The approved scenarios pass together, review and documentation are complete, and the owner has verified a separately authorised live run.

## Progress

- [x] Scope, PRD, RFC, CONTEXT and PLAN approved on 2026-12-15.
- [x] Five new tasks attached to the existing parent. The old four tasks stay closed.
- [x] Both implementations passed their focused controls and the combined local Gate.
- [x] Full suite at d158cf1 in isolated Docker on Ubuntu 24.04 and 22.04 (Linux arm64). Both runs passed 2,157 tests with eleven skips and 98.52% coverage. The eleven missing tool checks passed on macOS. The two systemd cases skipped in the supplemental macOS run passed on Linux.
- [x] Independent verification, correction of both major findings, re-review and documentation.
- [x] Isolated Linux tests used a local fixture with external networking disabled. All four timing controls passed in three final targeted rounds.
- [x] Checked the scheduled outcome before staging d158cf1. The scheduled run skipped an absent session. Its notification failed.
- [x] Corrected the Fullscreen permission check after the failed live run. Independent testing covered hidden controls, interrupted input, post-dispatch loss and ambiguous prompts.
- [x] Final independent review returned OK after two correction loops. The review used local fixtures.
- [x] Staged b056212 outside the production checkout with owner approval. Verified the existing session ended within one application attempt. The owner received the fallback text.
- [x] PR #31 merged at `5806f63` after all eight checks passed. The owner authorised release v1.1.7.
- [x] The owner confirmed the staged checkout in the external attendance system.
- [x] [PR #32](https://github.com/zoologov/horizon-tracker/pull/32) passed CI and merged at `e421672`. The annotated tag [v1.1.7](https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.7) points to this commit.
- [x] Verified the deployment, release archives, notes and published documentation.

## Results

| Bead | Status | Details |
|------|--------|---------|
| ht-zxj | Done | Corrected stale-form recovery, screenshot privacy and late polling. All previously failing browser checks passed on the second combined Linux run. |
| ht-2en | Done | Bounded Telegram recovery passed the independent adapter checks. The application-level result and public port are unchanged. |
| ht-ys9 | Done | Verified both adapters, including separate recovery, failure and skip outcomes. Three independent CLI regressions passed after failing against the old notifier. Linux and Darwin evidence is recorded in Beads. |
| ht-e4v | Done | Review found two major issues and activated the correction loop. |
| ht-6dq | Done | Covered page and session loss during menu reads and the poll pause. |
| ht-bik | Done | Reject repeated and conflicting fields before classifying delivery. |
| ht-5d3 | Done | Verified both review findings with controlled regressions and preserved the two independent probes. |
| ht-e30 | Done | Independent re-review returned OK. Both major findings were resolved. |
| ht-rgr | Done | Checked 20 relative links, all eight approved scenario names and 21 adapter scenario references. Updated the operating guide and six specifications. |
| ht-6ey | Done | Exact title, sentence, button ownership, visibility, click safety and CSS-only spacing covered. 2,180 tests passed on Linux with eleven tool skips. |
| ht-dr9 | Done | Added six independent controls and confirmed the final isolated source digest. |
| ht-dua | Done | Two major findings and one minor finding routed to correction, verification and re-review. |
| ht-5u2 | Done | Updated the four operational and adapter documents. Rechecked tests and sync. |
| ht-3hw | Done | Fail closed on interrupted input, require visible controls to disappear and ignore decorative SVG. |
| ht-7xb | Done | Seven independent browser probes passed. All 11 missing Docker tool checks passed on macOS. |
| ht-fpl | Done | Original two findings fixed. The last post-dispatch guard lookup exposed a new major issue. |
| ht-x4o | Done | Eight deterministic tests cover dismissal, loss and the negative controls. |
| ht-dik | Done | Post-dispatch controls and network-isolated Linux run passed. |
| ht-6rq | Done | Independent verdict OK for the complete correction range. |

## Notes

### Release verification on 2026-12-15

The [Release workflow](https://github.com/zoologov/horizon-tracker/actions/runs/49597893478)
succeeded on its third attempt after timeouts fetching the source and build dependencies.
Only verified Git objects were staged on the host. Actions installed the release.
[CI on main](https://github.com/zoologov/horizon-tracker/actions/runs/49597710610)
passed after retrying a browser dependency installation.

The host reported version 1.1.7 at `e421672`. All five probe checks passed.
The bot and both schedule timers were active and enabled. The published wheel and
source archive matched their SHA-256 digests and package metadata. The release
notes matched the changelog. All 48 checked portal assets loaded and all 13
declared contracts were confirmed. The live checkout below preceded deployment.

### Staged b056212 checkout on 2026-12-15

The published v1.1.6 installation remained unchanged. The owner authorised checkout
of an existing session only. No check-in ran. The client opened the desktop once and
granted Fullscreen. The route read timed out at 20,044 ms. A single recovery login
read fresh broker evidence at 30,500 ms. The follow-up status read agreed at
30,923 ms. The process exited successfully with zero failed checkout attempts.
The initial desktop log did not identify a Blast WebSocket by the expected path.
Both photo requests failed while connecting. Telegram accepted the first text
submission and the owner confirmed receipt. The temporary source was removed and
both original timers were verified active.

### Earlier staged d158cf1 trial

One owner-authorised trial of d158cf1 ran outside the scheduled installation. The desktop
opened, the check-in succeeded and its photo was delivered on the first send. Each checkout
attempt timed out before any confirmation marker. The owner confirmed the Fullscreen
permission was visible on the final image. Telegram delivered that photo on its second
connection attempt. The temporary source was removed and production remains on v1.1.6.
A new cycle requires separate permission. Confirm the Windows record externally, require a fresh
broker verdict within the first application attempt and check report receipt. Do not
infer delivery from a successful Horizon exit code. Live validation and publication
require separate owner decisions.


The earlier v1.1.6 check and the November experiment both required a later login to
establish that the desktop had no session. The owner confirmed the latest Windows records.
Both sends for the morning report encountered connection errors. The evening report arrived.
No direct production operation is authorised by this work item.

History for the earlier four children remains in BRIEF.md, Git and the tracker.

### Earlier work

The baseline suite was run before any code change on 2026-11-22: 2024 passed, 4 failed, 5 skipped. Three failures are
macOS child-process assertions in `test_entering_the_client_starts_nothing_until_a_step_needs_the_browser`; the fourth
was ShellCheck SC2329 for `clean_bytecode` in `scripts/mutation.sh`, since fixed and covered by an execution test. Later
runs distinguish the three remaining platform-specific baseline failures from regressions.

The staged live path right-clicked Start at remote `(20,700)`, left-clicked Run at `(85,600)`, replaced the field with
`shutdown /l`, and pressed Enter once. A following production check-out reported `already_logged_off`. The production
port reuses the dialog/paint readiness and focus guards at every action boundary and captures checkout evidence before
Enter. The diagnostic remains untracked. No live portal login was made from the development sandbox; the owner explicitly
authorised the VPS checks. The existing `.beads/issues.jsonl` modification and untracked `.DS_Store` / metrics files
predated HT-014 and are not part of its implementation.

The v1.1.5 production check-in succeeded, but all three checkout attempts stopped at `Horizon desktop not ready for
Windows input`. Their screenshots showed an empty Windows Run dialog left open by the staged diagnostics. The v1.1.6
follow-up recognises that window's language-independent frame and input geometry only between HTML Access dialog guards,
refocuses it and skips Win+X. A plain desktop or uncertain reading still uses the proven scaled Start/Run path.

The v1.1.6 evidence exposed two narrower defects. The Run detector used the old fixture geometry and sampled every
second row, missing the live one-pixel focused blue input borders. It now uses the measured geometry, accepts a
contrasting border and samples every row in both border bands. After Enter, the fresh launch-items list can carry
Fullscreen even when it already says `No Running items`; confirmation now cancels that dialog through the morning
Cancel-only helper before opening the tile menu. Offline checks recognise all three desktop evidence frames and reject
the launch-list frame. The production-shaped acceptance and integration regressions pass; a corrected candidate still
requires the VPS production check-out and attendance verification.

The subsequent review found that Fullscreen could arise during the post-Run wait or the pre-Enter page screenshot,
after the previous readiness guard. New local regressions inject both states and prove that Cancel, painted readiness
and restored surface focus now precede Ctrl+A, typing and exactly one Enter. The final focus also has a Cancel-only
clean-dialog check that fails closed before another key. Existing-Run geometry, fresh-list confirmation, safe
screenshots and the public contracts are unchanged. The full clean-room suite passed 2044 tests with 5 skips and only
the three recorded macOS child-process cases deselected; no live portal or release action was taken.

Merged cd694c65 was confirmed as the live source on 2026-11-26. Attempt 1 showed Fullscreen over Run after the final
guards with `shutdown /l` selected, then failed as `logoff_not_confirmed`; attempt 2 ended Windows but fresh-list
confirmation timed out, and attempt 3 skipped. The production correction grants only the exact initial Fullscreen
permission once during checkout, using the existing visible OK/Cancel controls and the full-hide barrier proven by the
earlier staged diagnostic. It awaits a delayed offer by visibility and restores painted surface focus before any
Windows input. Morning, other dialog text, every later offer and the actual fresh-list menu-click recovery stay
Cancel-only. No live portal, version, release, push or merge action is part of this correction.

PR #24 CI run 45557757282 then failed on both Linux test legs because the fixture omitted the requested fresh-list
Fullscreen dialog. Its initial route rendered before the asynchronous behaviour response, so a fast launch-items
response won the race. Delaying only the behaviour response reproduced the CI event list and assertion exactly. The
fixture now loads configuration before its first render; the adapter and its Cancel-only guard are unchanged. The
regression passed 20/20 tree repetitions and 10/10 clean-room repetitions, and the clean-room suite passed 2044 tests
with 5 skips and the three recorded macOS cases deselected. No Linux leg was entered locally.
