# Infrastructure

Adapters behind the ports the domain declares.

## Source

`src/horizon_tracker/infrastructure/`

## Modules

| Module | One responsibility |
|--------|--------------------|
| `horizon_playwright.py` | [PlaywrightHorizonClient](features/horizon-playwright-client/SPEC.md) drives HTML Access in headless Chrome. It waits for a painted desktop, disconnects in the morning and signs out through Windows in the evening. After one Enter, the broker must confirm sign-out on the named desktop within 60 seconds by default. The adapter can log in once more to read the list without reopening the desktop. |
| `isdayoff.py` | asks the isdayoff.ru production calendar whether a date is a working day: the `WorkingDayCalendar` port; any failure answers `None` |
| `telegram.py` | [TelegramNotifier](features/telegram-notifier/SPEC.md) sends the localized run report as a photo or text. It retries a failed connection once per method and stops when delivery is uncertain. The command transport shares its token masking helpers. |
| `telegram_bot.py` | carries the owner's messages to the bot and its replies back: the `BotTransport` port (`TelegramBotTransport(token, client)`); `poll` long-polls `getUpdates` (30 s, messages only) and returns the text messages, skipping and confirming any other update; `reply` is `sendMessage`; a refusal or network error is logged by status or type and raised as `BotTransportError`, never with the token |
| `config.py` | reads the service's settings from environment variables and refuses an incomplete set (`Settings.from_env`, `ConfigError`); `repr` masks the password, token, username, chat id and the jitter seed; it parses `HT_CHECKIN_RANGE`, `HT_CHECKOUT_RANGE`, `HT_SESSION_LENGTH_MINUTES`, `HT_SESSION_EXTRA_MAX_MINUTES`, `HT_WINDOW_GRACE_MINUTES` and the optional `HT_JITTER_SEED` into the domain's `TimeRange`/`timedelta` values, validated at load by the domain's own rules, reads `HT_LANGUAGE` (`en` by default, `ru`; `language_from_env`) and `HT_STATE_DIR` (`/opt/horizon-tracker/state` by default; `absences_file` is `absences.json` in it), and refuses the retired `HT_CHECKIN_WINDOW`/`HT_CHECKOUT_WINDOW` with a hint; a `ConfigError` carries its problem as a `Message`, English in `str`, and a refusal by the domain's rules carries the domain's reason as a `Message` too |
| `absence_store.py` | keeps the owner's absences in one JSON file: the `AbsenceStore` port (`JsonAbsenceStore(path)`); `{"last_issued": N, "absences": [...]}` with ISO dates, a missing file is the empty book, a malformed one raises `AbsenceStoreError`; the write is atomic (a temporary file, `fsync`, `os.replace`), the file 0600 and a state directory it creates 0700 |
| `clock.py` | the `Clock` port on the system's wall clock in the service's time zone (`SystemClock`) |
| `artifacts.py` | the `ArtifactStore` port on a directory: names screenshots and rotates them (`prune()` is called once per run by the CLI, best-effort) |

Adapter tests never reach the real portal: the Playwright adapter runs against a
static copy of the client's markup under `tests/fixtures/htmlaccess/` served on
localhost by `tests/support/htmlaccess_portal.py` (`tests/integration/infrastructure/`
and the scenarios of `client_dialog_in_the_photo.feature` and `windows_sign_out.feature`), and the HTTP adapters run
on `httpx.MockTransport`.

## Features

Each feature has a `SPEC.md` (Purpose, How it works, Invariants, API, Testing):

- **[Horizon Playwright client](features/horizon-playwright-client/SPEC.md)** —
  `horizon_playwright.py` limits screenshots to the desktop and launch list. The
  adapter skips page screenshots if login controls remain or the page cannot be
  inspected. Checkout checks one visible Fullscreen title, the exact permission
  sentence with an optional final period and both controls in the same modal.
  It checks the two button labels independently of their visual spacing.
  It may grant the initial offer once even without a message ID. Morning and later
  dialogs remain Cancel-only. Hidden copies do not prevent dismissal. A temporary
  browser guard blocks Enter after interrupted command input or a change of target.
  An explicitly blocked Enter ends the attempt. If page loss or navigation prevents
  the final guard read after Enter, the adapter can still check the broker within
  the original deadline. Confirmation requires the named tile and a present, hidden
  Log Off item. An ordinary status read closes any menu still visible on that tile
  before reopening it. Losing the page or session during a read or between polls
  allows one recovery login across all confirmation steps. The adapter then checks
  the fresh list without repeating Windows input.
- **[isdayoff.ru calendar](features/isdayoff-calendar/SPEC.md)** — `isdayoff.py`: the
  day code turned into `True`, `False` or `None`.
- **[Telegram notifier](features/telegram-notifier/SPEC.md)** — `telegram.py` shares one
  90-second budget across photo and text submissions. Repeated JSON fields or
  contradictory replies leave delivery uncertain and stop further submissions.
  The adapter logs one outcome without report content or credentials. A delivery
  failure leaves the run result unchanged.
- **[Settings](features/settings/SPEC.md)** — `config.py`: the environment variables,
  their defaults and checks, and the masked `repr`.
- **[Artifact store](features/artifact-store/SPEC.md)** — `artifacts.py`: screenshot
  names and the 14-day rotation.
- **[System clock](features/system-clock/SPEC.md)** — `clock.py`: the production
  `Clock`.
- **[Absence store](features/absence-store/SPEC.md)** — `absence_store.py`: the
  absences file, its refusals and the atomic private write.
- **[Telegram bot transport](features/telegram-bot/SPEC.md)** — `telegram_bot.py`:
  long polling for the owner's text messages and the replies, a failure raised, never a
  logged token.

`config.py`, `clock.py` and `artifacts.py` are three nodes rather than one
`runtime-config` node: reading the settings and implementing two ports are three
responsibilities.

## Dependencies

- Depends on: `domain` (the ports it implements)
- Used by: `cli`
