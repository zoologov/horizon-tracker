# ACTIVE: HT-015 — Move Horizon Tracker to a dedicated VPS

> **Last updated:** 2026-12-15
> **Phase:** Development

---

## Current Bead

**Bead:** BEAD-01 — Prepare, verify and hand over the dedicated host (ht-af3)
**Goal:** Stage the current release without affecting the neighbouring service or any live Windows session.
**Done when:** The cutover, acceptance checks, observation period and owner-approved retirement are complete.

## Progress

- [x] Confirmed that the last published tag is v1.1.6. Proved one complete public web client download on the new host. Access was intermittent.
- [x] Owner confirmed a separate bot and authorised read-only inspection of the old tracker and a protected copy of the absence file.
- [x] Matched the old host and new checkout to v1.1.6 at ca53874. Transferred the state snapshot directly between SSH connections, verified the digest and restored it as horizon with mode 0600.
- [x] Set up the locked Python runtime, verified all 12 installed packages and installed all five units without enabling them.
- [x] Verified time synchronisation, 2 GiB of swap, automatic security updates and a fresh SSH connection through the new firewall.
- [x] Both candidate portal checks passed with synthetic settings. Chrome loaded a visible username field through the verified gateway without supplying credentials. The general address timed out in a separate browser test.
- [x] Restored an authenticated encrypted snapshot in memory on the Mac. Its digest matched the staged file. Daily encrypted snapshots and ten-minute host checks are active. Schedule checks await activation.
- [x] Applied the OS package updates and verified the SSH configuration and boot files.
- [x] Booted the approved new kernel. Reconnected via SSH, checked NTP, UFW, both swap files and the two staging timers. The three production units remain disabled. No further OS updates were available.
- [x] All five public probe checks passed after reboot. Both dry runs reported a schedule with synthetic settings. Verified calendar access and the isolated fallback path.
- [x] Upstream HTTPS fetch timed out repeatedly. Verified the local SHA path, locked runtime sync and operator bundle procedure with the published release.
- [x] Rechecked 1,899 Linux unit cases with 3 skips and 1,897 macOS unit cases with 5 skips. The initial Linux full run stopped early after two browser timing failures and archive metadata errors. The corrected fixture scenarios and the interception control passed three consecutive Linux runs. CI will run the whole suite on the PR.
- [x] Confirmed the owner updated the bot secret in the environment. The owner approved publishing this branch for review. The service has not consumed the new secret yet.
- [ ] Transfer and verify state. Confirm isolated secrets and a rollback path.
- [ ] Perform the approved switchover, run owner checks and enable the schedule.
- [ ] Verify monitoring and observe the first five working days. Obtain approval to retire the old installation.

## Results

| Bead | Status | Details |
|------|--------|---------|
| ht-af3 | In Progress | The dedicated host is staged. Cutover awaits a separate decision. |

## Notes

The dedicated worktree is based on origin/main at 2e27ce6, while the staged runtime is
the last published release. No application code is changing in this task. The workflow
changes must reach main before a manual release uses them. Keep the private key of the
backup certificate on the owner workstation. Only encrypted state has been retained there.
The ops guide covers restore and cutover. A separate off-site alert channel and automated
off-site copies still need an owner-selected destination.

Production bot and timers stay on the original host until the authorised cutover. A normal Release job starts the bot immediately. No passwords, private keys, absence details or internal addresses belong here.
