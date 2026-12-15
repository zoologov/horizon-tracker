# Telegram notifier

`TelegramNotifier` implements the `Notifier` port. It attempts delivery to the owner's
Telegram chat and records one outcome without changing the result of the run.

## Source

`src/horizon_tracker/infrastructure/telegram.py`

## Specification

### Purpose

The owner receives the report in the language selected by `HT_LANGUAGE` (English by
default). A successful or failed run can carry a screenshot. The notifier prefers a photo
with the report as its caption. It avoids sending a second message when the first one
might already have reached `TELEGRAM_CHAT_ID`.

### How it works

`send(report)` starts a 90-second monotonic budget, calls `render(report, language)` once
and reads the screenshot bytes once if a path is present. Photo attempts reuse the same
bytes and filename. The text message uses the same rendered text as the photo caption.

A report without a readable screenshot goes directly to `sendMessage`. Otherwise the
notifier tries `sendPhoto` first. Each method allows one retry after one second, only
for `httpx.ConnectError` or `httpx.ConnectTimeout`. The notifier skips the wait if it
would consume the remaining time. At most four requests start. Each request uses the
smaller of 20 seconds and the remaining time as the HTTPX timeout. HTTPX applies this
limit to individual phases, so a request can finish after the deadline. No new request
starts after expiry.

Only a JSON object with unique keys can confirm delivery or refusal. A duplicate key
anywhere in the response invalidates it, even when both values agree. Invalid numeric
constants such as `NaN` also leave delivery uncertain.

| Evidence | Outcome | Next action |
|---|---|---|
| HTTP 200 with boolean `ok=true` and no `error_code` | `delivered` | Stop. |
| HTTP 200 or 4xx with boolean `ok=false` and no `result` | `refused` | For a photo, try text if time remains. |
| Both connection attempts failed | `unavailable` | For a photo, try text if time remains. |
| Read or write failure, another HTTPX error, malformed or conflicting reply, redirect, 5xx or any other response | `uncertain` | Stop. Telegram may have accepted the report. |
| Too little time to start the next submission | `deadline` | Stop. |

The notifier never follows redirects. It never retries an explicit refusal. A second
submission after a lost reply could duplicate the report. An outage can leave the owner
without a message.

### Diagnostics

A single terminal record gives `outcome`, `method`, `photo_attempts`, `text_attempts`
and an HTTP status or error class. The outcome describes the final method. A text
fallback adds the photo outcome in `screenshot` and its `photo_status` or `photo_error`.
An unreadable screenshot appears as `screenshot=unreadable` with zero photo attempts.
A successful delivery without fallback uses INFO. Other results use WARNING. The records
omit the report, file path, chat ID, token, URL, server text and exception message.

The constructor installs one filter on the `httpx` logger. For a report submission it
keeps only the request method, Telegram host and Bot API method. Other calls retain
the command bot's existing token masking.

## Invariants

- `send()` never raises for a delivery failure.
- The module never logs a URL or an unredacted error.
- The screenshot is an attachment. The text never names its path.
- A malformed token (not `<bot id>:<secret>`) or an empty chat id is refused at
  construction with `ValueError`, whose message never echoes the token. The CLI turns
  that refusal into a configuration error for `TELEGRAM_BOT_TOKEN`.

## API

Module `src/horizon_tracker/infrastructure/telegram.py`:

- `TelegramNotifier(token: str, chat_id: str, client: httpx.Client, language: Language)`
  — implements `Notifier`; `send(report: RunReport) -> None`. The language has no default,
  so no caller gets English by forgetting it.
- `BOT_API_URL` — `"https://api.telegram.org/bot{token}/{method}"`.
- `TIMEOUT_SECONDS` — `20.0`.

The token discipline is public because the bot transport (`telegram-bot`) calls the same
API with the same token and imports it from here instead of repeating it:

- `check_bot_token(token: str) -> None` — raises `ValueError` for a token not shaped
  `<bot id>:<secret>`, without echoing it;
- `redact_token(text: str, token: str) -> str` — the text with the token masked as
  `<token>`;
- `mask_token_in_httpx_log() -> None` — installs the masking filter on the `httpx`
  logger, once per process;
- `bot_api_description(response: httpx.Response) -> str` — the API's `description` of a
  failure, or `(no description)`.

## Testing

`tests/unit/infrastructure/test_telegram.py` checks submission counts, timeout limits,
payload reuse and privacy with `httpx.MockTransport` and a simulated monotonic clock.
The four CLI scenarios in `tests/acceptance/features/telegram_delivery.feature` use a
scripted Bot API that tracks submissions separately from messages received by the owner.

- `A transient Telegram connection failure delivers one notification after retry`
- `Exhausted photo and text delivery attempts leave the run result unchanged`
- `An uncertain Telegram delivery is not submitted again`
- `A conflicting Telegram reply does not trigger another message`

`tests/integration/test_cli.py` simulates a connection timeout followed by an accepted
retry whose reply is lost. It checks the checkout exit code, Horizon call counts and
single recorded message for success after a later attempt, failure and an initial skip.
Each case logs `uncertain` once without exposing the error text.

The acceptance suite runs the real notifier over a recording Bot API
(`tests/support/bot_api.py`), built by the CLI's own `build_notifier` from the settings
the command loaded. Most feature files quote the notification in Russian, so the
acceptance scene builds the notifier in `ru`. The scenarios of `language.feature` leave
the language to `HT_LANGUAGE`, so their notifier is built the way the service builds it.
Scenarios (`tests/acceptance/features/notifications.feature`):

- `A failed run sends the reason and a screenshot`
- `A notification never contains the password`

Scenarios (`tests/acceptance/features/screenshot_preview.feature`), on a fake Horizon
client:

- `A successful check-in sends a screenshot of the opened desktop`
- `A successful check-out sends a screenshot of the launch list without a session`
- `A check-in whose screenshot failed still reports success as text`

Scenarios (`tests/acceptance/features/language.feature`):

- `A notification is rendered in the configured language`
- `The default language is English`
- `A blank HT_LANGUAGE reads as the default English`

## Dependencies

Derived from the imports on reindex.

- Depends on: `messages`, `run-report`
- Used by: `cli`, `telegram-bot`
- External contracts (declared in `.beadloom/_graph/landscape.yml`, not derived): consumes
  `http:telegram-sendMessage` and `http:telegram-sendPhoto` from
  [`telegram-bot-api`](../../../external/telegram-bot-api/SPEC.md), and produces
  `notification:run-report` for [`owner-chat`](../../../external/owner-chat/SPEC.md)

## Parent

`infrastructure` — [infrastructure README](../../README.md)
