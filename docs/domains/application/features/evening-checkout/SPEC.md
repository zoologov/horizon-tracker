# Evening check-out

Signs out of the desktop's Windows session through the open desktop and confirms that
the broker reports `NO_SESSION`. A desktop with no session is reported as already logged off.

## Source

`src/horizon_tracker/application/checkout.py`

## Specification

### Purpose

At the day's drawn check-out moment (the check-in plus `HT_SESSION_LENGTH_MINUTES` and
up to `HT_SESSION_EXTRA_MAX_MINUTES`, clipped into `HT_CHECKOUT_RANGE`, default
16:30-17:10) the accounting system must see the Windows logoff on the VM. The check-out ends the session that the morning check-in left running, and confirms the
end by the session state rather than by the click.

### How it works

`EveningCheckout.run(force=...)` creates one `_CheckoutAttempt` for the run and hands
it to `WindowedRun.run(RunKind.CHECKOUT, ...)`. The run loop waits for the drawn moment
and decides each attempt (see the [windowed run](../windowed-run/SPEC.md)). One attempt:

1. `client.login()`, then reads the desktop's session state;
2. on the run's first attempt, keeps that state as the state the run first saw;
3. if a session exists, `client.log_off(desktop)`, which answers with the path of its
   screenshot of the launch list without the session or `None`, and reads the state
   again.

The [Playwright adapter](../../../infrastructure/features/horizon-playwright-client/SPEC.md)
shares a single confirmation deadline and at most one recovery login across `log_off`
and the immediate `desktop_status` check. Recovery reads the broker without opening the
desktop again. A later application attempt starts a new login and can repeat the Windows
action if the broker still shows a session.

The first observed state determines how the run interprets a later empty session.

- **Success.** If `checkout_succeeded(before, after)` holds, the report is `SUCCEEDED`.
  It carries the screenshot path from `log_off`, if any. The notifier tries the photo
  with the report as its caption, or text when the screenshot is unavailable.
- **Skip.** If the first read found no session, the run ends as `SKIPPED` with
  `Reason.ALREADY_LOGGED_OFF`. There is nothing to log off or retry.
- **Failure.** An active session after `log_off` yields `FAILED` with
  `Reason.LOGOFF_NOT_CONFIRMED` and no screenshot. The run loop retries a failure
  while the window and attempt limit allow.

Windows can end the session even when `log_off` or the subsequent status check raises
`HorizonClientError`. The attempt fails with the error's reason and optional screenshot.
If the next attempt finds no session, the first observation of a session still counts.
The retry succeeds without calling `log_off`. Its report uses text because no screenshot
carries over from an earlier attempt.

`steps()` lists the four steps as `Message`s (keys `plan.step.login` and
`plan.step.checkout.*`); `horizon checkout --dry-run` prints them in the configured
language, followed by the loop's steps.

## Invariants

- A desktop that had no session when the run first looked is never reported as logged
  off by this run.
- `log_off` is called only when a session exists.
- Only a successful report carries the success screenshot, and only the one taken in
  the attempt that succeeded. A failed attempt reports the screenshot of its
  `HorizonClientError`, if any. A forced run behaves the same.
- The memory of the first-seen state lives for one run; the next run starts fresh.

## API

Module `src/horizon_tracker/application/checkout.py`:

- `EveningCheckout(client: HorizonClient, clock: Clock, runner: WindowedRun, desktop:
  str)` — frozen:
  - `kind -> RunKind` — property, `RunKind.CHECKOUT`;
  - `run(*, force: bool = False) -> RunReport`;
  - `steps() -> tuple[Message, ...]`.

`_CheckoutAttempt` is internal: the attempt callable that remembers the first-seen state.

## Testing

Tests: `tests/unit/application/test_checkout.py`, `tests/unit/test_cli.py`.

Scenarios (`tests/acceptance/features/evening_checkout.feature`):

- `Evening check-out logs the desktop off`
- `Evening check-out on an already logged-off desktop reports it and stops`

Scenarios (`tests/acceptance/features/screenshot_preview.feature`):

- `A successful check-out sends a screenshot of the launch list without a session`
- `A check-out confirmed only on its retry reports success as text`, with one example
  for each way a confirmation is lost

Two scenarios in `tests/acceptance/features/windows_sign_out.feature` use the local
HTML Access fixture and allow exactly one application attempt. This isolates recovery
inside the adapter from a later run-loop retry.

- `A fresh login confirms Windows sign-out within the first check-out attempt after a list timeout`
- `An inconclusive broker read never confirms sign-out`

The drawn-moment scenarios in `randomised_moments.feature` run the check-out as well.

## Dependencies

Derived from the imports on reindex.

- Depends on: `messages`, `ports`, `run-report`, `schedule`, `session-state`, `windowed-run`
- Used by: `cli` (through the `application` package)

## Parent

`application` — [application README](../../README.md)
