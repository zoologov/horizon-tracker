# BRIEF: HT-015 — Move Horizon Tracker to a dedicated VPS

> **Type:** chore
> **Status:** Approved
> **Created:** 2026-12-15

---

## Problem

Running the tracker on the neighbouring service's host couples their maintenance. The shared Telegram consumer reported in ht-uhk can interrupt both bots. A failed scheduled run and inconsistent portal connectivity make a blind cutover unsafe.

## Solution

The owner approved the staged migration on 2026-12-15. Prepare the dedicated host with the existing tagged release. Keep the schedule and bot off until the production handover. Verify the browser and HTML Access from the target. Preserve the old installation for rollback. Separate the messaging identity and the deploy key. Keep the pending HT-014 checkout change out of this release.

## Axes

> **Derived by:** `beadloom impact deploy/bootstrap.sh` over `deploy`
> **Seed:** none — no name the target reaches performs a declared effect under rule `reaches-an-effect-sink`, so every axis below is unresolved and not empty
> **Unresolved:** 1 no-seed, 1 sweep-narrower-than-the-project, 1 unreadable-target

| Axis | Node | Sites | Owns unread | In scope | Why |
|---|---|---|---|---|---|
| co-writers | — | unresolved — this derivation reads Python source and could not read deploy/bootstrap.sh, so nothing that file defines was read and no caller or writer of it was found | — | yes | Host provisioning is in the approved plan. |
| callers | — | unresolved — this derivation reads Python source and could not read deploy/bootstrap.sh, so nothing that file defines was read and no caller or writer of it was found | — | no | The service interface and entry points stay unchanged. |


The Python impact analysis cannot inspect shell or systemd files. Host contracts were reviewed separately with Beadloom and the deployment guide. The operation applies to vps-host. The workflow summary must suppress probe output that could contain private absence information, regardless of the probe exit status. GitHub environment values change only during the approved handover.

## Beads

| ID | Tracker | Name | Priority |
|----|---------|------|----------|
| BEAD-01 | ht-af3 | Prepare, verify and hand over the dedicated host | P1 |

## Acceptance Criteria

- [x] Verify the release SHA and locked runtime, Chrome startup, time sync, memory and disk, access policies and update schedule.
- [x] Confirm that the candidate host can retrieve HTML Access and run a local smoke check. Check the calendar separately.
- [ ] Preserve the absence file and last issued ID across the handover. Verify a protected backup and restore.
- [ ] Use a dedicated Telegram poller and deployment identity. Confirm alerts and missed-run monitoring.
- [ ] Stop the old scheduler and writer before starting replacements. Check both manual actions and their external outcomes with the owner before enabling new timers.
- [ ] Check five working days of scheduled outcomes. Retire the old install only with the owner's approval.

## Non-behavioural declaration

| Node | Reason it carries no behaviour |
|------|-------------------------------|
| vps-host | This operation moves the existing release and its state. The Python contracts, scheduling decisions and portal actions stay unchanged. |
