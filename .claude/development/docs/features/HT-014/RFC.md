# RFC: HT-014 — Confirm sign-out and deliver run reports

> **Status:** Approved
> **Created:** 2026-12-15

---

## Overview

Keep the existing HT-014 parent. Add two independent adapter corrections. The deployed
version is v1.1.6. Development starts at main 25be313, including its existing dialog
guards. The local cee5896 experiment provided useful failure evidence. It stays on its original branch.

## Motivation

### Problem

The old trial accepted the Fullscreen prompt yet its first confirmation still timed out.
On the dedicated host, a subsequent broker read confirmed sign-out after a first-attempt
timeout. The logs do not identify the exact stalled operation. A lost photo and text
notification both reported connection errors. A static IPv4 preference alone failed in
an independent connectivity check.

### Solution

Recover broker evidence inside the current checkout attempt. Bound retries of undelivered
notifications independently of Horizon actions. Add phase-level, privacy-safe diagnostics.

## Technical Context

### Constraints

- Python 3.12+, uv, synchronous Playwright, system Chrome and HTTPX. Tests use the local HTML Access fixture and fake Telegram transport.
- Keep Clean Architecture boundaries, synchronous public ports, existing login safeguards and schedule decisions.
- Do not broaden consent to unknown dialogs. Keep morning and post-input handling Cancel-only.
- Never log credentials, Telegram payloads, URLs, chat identifiers or raw exceptions. No new login screenshots.

### Affected Areas

The two adapters own these changes. Exercise their callers with existing contracts.
The owner approved this scope on 2026-12-15. The generated analysis could not derive
a unique effect seed. Keep those limitations visible and verify the paths in tests.

## Axes

**Windows sign-out**

> **Derived by:** `beadloom impact log_off` over `src/horizon_tracker`
> **Seed:** none — no name the target reaches performs a declared effect under rule `reaches-an-effect-sink`, so every axis below is unresolved and not empty
> **Unresolved:** 19 name-defined-more-than-once, 1 no-seed, 20 unresolved-terminator-name

| Axis | Node | Sites | Owns unread | In scope | Why |
|---|---|---|---|---|---|
| co-writers | — | unresolved — no declared effect rule found a sink this target reaches, so there is no commit point to ask who else writes through | — | no | No effect sink resolved. Check the two named adapters explicitly. |
| callers | absence-service | 5 — `src/horizon_tracker/application/absence_service.py:69` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | artifact-store | 2 — `src/horizon_tracker/infrastructure/artifacts.py:34` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | bot-loop | 4 — `src/horizon_tracker/application/bot_loop.py:66` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | cli | 1 — `src/horizon_tracker/cli.py:292` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | evening-checkout | 1 — `src/horizon_tracker/application/checkout.py:65` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | morning-checkin | 1 — `src/horizon_tracker/application/checkin.py:57` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | probe | 4 — `src/horizon_tracker/application/probe.py:119` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | schedule | 1 — `src/horizon_tracker/domain/schedule.py:48` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | settings | 1 — `src/horizon_tracker/infrastructure/config.py:95` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | system-clock | 2 — `src/horizon_tracker/infrastructure/clock.py:16` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | windowed-run | 9 — `src/horizon_tracker/application/windowed_run.py:148` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `__init__`: 1 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `login`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `desktop_status`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `open_desktop`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `capture_open_desktop`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `disconnect`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `log_off`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `client_bundles`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `browser_version`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `is_working_day`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `send`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `now`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `sleep`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `screenshot_path`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `__init__`: 1 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `load`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `save`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `poll`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `reply`: 0 branch(es), 0 exit form(s), over every call | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | horizon-playwright-client | `_log_screenshot_failure`: 1 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_remaining_ms`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_click_remote`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_largest_surface`: 3 branch(es), 3 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_run_dialog_in_frame`: 2 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_frame_is_painted`: 3 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_close_quietly`: 1 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_offered`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_css_string`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_route`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `__init__`: 1 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `__repr__`: 0 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `__enter__`: 0 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `__exit__`: 1 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `login`: 3 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `desktop_status`: 2 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `open_desktop`: 2 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `capture_open_desktop`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_nonblank_frame`: 1 branch(es), 4 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_pause_between_samples`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_wait_for_desktop_input`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_desktop_input_sample`: 1 branch(es), 4 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_dialog_in_the_way`: 2 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `disconnect`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_refocus_ready_surface`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_windows_run_is_open`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_await_checkout_fullscreen`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_grant_checkout_fullscreen`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_open_windows_run`: 2 branch(es), 3 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `log_off`: 5 branch(es), 3 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `client_bundles`: 3 branch(es), 3 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `browser_version`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `close`: 4 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_desktop_is_open`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_blast_socket_open`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_tile_session_state`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_broker_session_state`: 2 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_open_fresh_tile_menu`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_wait_for_client_dialog_hidden`: 1 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_login_verdict`: 1 branch(es), 3 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_settle_desktop`: 4 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_tile`: 2 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_launch_items_page`: 3 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_reload_launch_items`: 2 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_open_tile_menu`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_close_tile_menu`: 1 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_driver`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_launch`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_new_page`: 2 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_release_context`: 0 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_record_websocket`: 1 branch(es), 0 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_live_page`: 2 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_url`: 0 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_poll`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_step`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_failure`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | horizon-playwright-client | `_screenshot`: 4 branch(es), 2 exit form(s), over every call | none | yes | Owns the fresh broker read and confirmation controls. |
| branches | absence-service | `add`: 3 branch(es), 3 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | absence-service | `list`: 3 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | absence-service | `delete`: 2 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | absence-service | `edit`: 4 branch(es), 4 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | absence-service | `_first_day_to_enter`: 1 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | bot-loop | `run_forever`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | bot-loop | `run_once`: 2 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | bot-loop | `_answer`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | bot-loop | `_reply_text`: 1 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | morning-checkin | `_attempt`: 2 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | evening-checkout | `__call__`: 4 branch(es), 3 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | probe | `_portal`: 1 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | probe | `_calendar`: 2 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | probe | `_chrome`: 2 branch(es), 3 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | probe | `_absences`: 1 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `run`: 3 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `first_decision`: 2 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `_absence`: 1 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `_absent`: 1 branch(es), 1 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `_report`: 2 branch(es), 1 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `_verdict`: 1 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `_decide`: 1 branch(es), 1 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `_attempts`: 2 branch(es), 3 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | windowed-run | `_make`: 1 branch(es), 3 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | cli | `_todays_moments`: 1 branch(es), 1 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | schedule | `__init__`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | artifact-store | `screenshot_path`: 1 branch(es), 1 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | artifact-store | `prune`: 1 branch(es), 2 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | system-clock | `now`: 1 branch(es), 1 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | system-clock | `sleep`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | settings | `__init__`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |


**Telegram reports**

> **Derived by:** `beadloom impact src/horizon_tracker/infrastructure/telegram.py` over `src/horizon_tracker`
> **Seed:** none — no name the target reaches performs a declared effect under rule `reaches-an-effect-sink`, so every axis below is unresolved and not empty
> **Unresolved:** 3 name-defined-more-than-once, 1 no-seed, 4 unresolved-terminator-name

| Axis | Node | Sites | Owns unread | In scope | Why |
|---|---|---|---|---|---|
| co-writers | — | unresolved — no declared effect rule found a sink this target reaches, so there is no commit point to ask who else writes through | — | no | No effect sink resolved. Check the two named adapters explicitly. |
| callers | ports | 2 — `src/horizon_tracker/domain/ports.py:29` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | schedule | 1 — `src/horizon_tracker/domain/schedule.py:48` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | settings | 1 — `src/horizon_tracker/infrastructure/config.py:95` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | telegram-bot | 4 — `src/horizon_tracker/infrastructure/telegram_bot.py:42` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| callers | windowed-run | 1 — `src/horizon_tracker/application/windowed_run.py:235` | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | telegram-notifier | `mask_token_in_httpx_log`: 2 branch(es), 0 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | telegram-notifier | `check_bot_token`: 2 branch(es), 1 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | telegram-notifier | `redact_token`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | telegram-notifier | `bot_api_description`: 1 branch(es), 2 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | telegram-notifier | `filter`: 1 branch(es), 1 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | telegram-notifier | `__init__`: 2 branch(es), 1 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | telegram-notifier | `send`: 2 branch(es), 1 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | telegram-notifier | `_call`: 2 branch(es), 2 exit form(s), over every call | none | yes | Owns report delivery and fallback. |
| branches | windowed-run | `_report`: 2 branch(es), 1 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `__init__`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | ports | `__init__`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | schedule | `__init__`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | settings | `__init__`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | telegram-bot | `__init__`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | telegram-bot | `poll`: 4 branch(es), 3 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | telegram-bot | `reply`: 1 branch(es), 0 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |
| branches | telegram-bot | `_call`: 3 branch(es), 5 exit form(s), over every call, from a caller's seat | none | no | Check compatibility only. The owner limited implementation to the two adapters. |


## Proposed Solution

### Approach

**Horizon.** Start a monotonic confirmation budget after the single Enter. Use the existing
logoff timeout (60 seconds in production), reserve time for recovery and bound nested waits
by the remaining time. Read the named desktop from a fresh list. If the desktop route stalls,
the list never becomes readable or the client loses the portal session, allow at most one
fresh login in a new browser context during this confirmation. Read the target tile without
opening a desktop or sending more Windows input. Keep polling a still-active session within
the budget. Never turn an absent tile, a missing logoff control, a disconnect or an expired
deadline into success. Require a fresh, present, hidden logoff item for the correct desktop.
Handle delayed client dialogs on the confirmation path, including the public status read
immediately after logoff. Preserve failure semantics for explicit refusals and unrelated
obstructions. Log sanitized phase, elapsed time and outcome. Keep normal authentication,
the initial permission guard and the outer retry contract intact.

**Initial dialog clarification, 2026-12-15.** The owner approved one checkout-only
OK for a single visible dialog titled `Fullscreen` containing exactly
`Click OK to grant permission for full screen.` with one optional final period,
after whitespace normalization. Require its own unique visible OK and Cancel.
An absent message ID must never cause an action timeout. Recheck at click time.
For unknown or ambiguous content retain Cancel-only handling and fail closed on
an uncleared overlay. No changes to morning dismissal or post-Enter recovery.

**Telegram.** Render the report once and reuse the same payload. A ConnectError or
ConnectTimeout permits one retry of that method after one second. Allow two photo attempts
and two text attempts at most. Keep the 20-second HTTPX timeout capped by the remaining
shared 90-second budget. Do not start another send after the deadline. Preserve text
fallback for an unreadable photo, explicit rejection or exhausted pre-send connection
failures. Never retry an explicitly refused method. A lost response, write failure or
other ambiguous delivery stops the report without resubmission or fallback. Log one
terminal outcome with safe method, attempt counts and status or error class. Preserve
localization, redaction and the run's exit code.

### Changes

| File / Module | Change |
|---|---|
| horizon-playwright-client | Bounded confirmation-only recovery and safe stage evidence. |
| telegram-notifier | Bounded pre-send retries, text fallback and an explicit uncertain outcome. |
| Local fixtures and acceptance, integration and unit checks | Exercise positive and negative branches, retry bounds and privacy. |
| Adapter specifications and relevant external contracts | Document actual behavior, observable limits and troubleshooting. |

### API Changes

None. No new settings, files containing private reports, background units or bot commands.

## Alternatives Considered

### Option A: Accept any initial dialog or repeat desktop input

The previous structural-grant trial timed out even after OK. Repeating input risks a
second Windows action. Keep recovery read-only with respect to the desktop.

### Option B: Retry every Telegram failure or persist a new queue

An ambiguous reply can already represent a delivered report. A queue adds persistent
private state and changes the lifecycle. Both exceed the agreed scope.

## Risks

| Risk | Probability | Impact | Mitigation |
|---|---|---|---|
| A partially rendered list appears empty | Medium | High | Verify the named tile and actual menu item. Test missing elements. |
| Another network fault exhausts the budget | Medium | Medium | Preserve failure and report the phase. Keep outer retries unchanged. |
| HTTP phase timeouts overrun a nominal deadline | Medium | Medium | Cap each timeout and check the budget before every send. A synchronous phase timeout cannot enforce a hard wall-clock cutoff. |
| A lost response leaves delivery uncertain | Medium | Medium | Report uncertainty, avoid duplicate sends and retain the original run result. |

## Open Questions

| # | Question | Decision |
|---|---|---|
| Q1 | What part of live confirmation stalled? | Defer attribution until a separately authorised VPS check provides sanitized phase, elapsed time and outcome evidence. Later absence alone cannot identify which step stalled. Fixture tests establish possible failure paths. |
| Q2 | When may a live cycle be attempted? | Separate owner approval after local verification. Real portal use is limited to the VPS. No release in this work. |
