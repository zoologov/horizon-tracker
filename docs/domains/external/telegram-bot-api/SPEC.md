# Telegram Bot API

The Telegram Bot API at `api.telegram.org`, the HTTP interface a bot is driven through. An
external system: this repository holds no code of it and declares only the methods the
service calls.

## Source

None in this repository. The node's `source` in `.beadloom/_graph/landscape.yml` is this
file, so the graph has no sourceless node.

## Specification

### Purpose

The notifier posts run reports to the owner's chat. The owner writes absence commands
to the same bot. The command transport reads those commands and posts replies. The two
clients use different delivery policies.

### Contracts

Three contracts, one per method, each declared from both ends in `landscape.yml`. The
portal's map shows each as a dependency with a presence verdict. `sendMessage` has two
consumers, `telegram-notifier` and `telegram-bot`.

Both consumers use `POST https://api.telegram.org/bot<token>/<method>`. The bot token
(`TELEGRAM_BOT_TOKEN`) is part of the URL. The notifier posts form fields including
`chat_id` (`TELEGRAM_CHAT_ID`). The command transport posts a JSON object.

**Run reports.** The [notifier](../../infrastructure/features/telegram-notifier/SPEC.md)
gives `sendPhoto` and `sendMessage` one shared 90-second budget. Each method permits two
attempts, with a one-second pause only after a failed connection (`ConnectError` or
`ConnectTimeout`). HTTPX phase timeouts are capped at 20 seconds and the time remaining.
The budget limits new submissions. An in-flight request can finish later.

The notifier accepts HTTP 200 with boolean `ok=true` and no `error_code` as delivered.
HTTP 200 or 4xx with boolean `ok=false` and no `result` is an explicit refusal.
Both require a JSON object with unique fields. Duplicate keys at any depth, invalid
numeric constants, contradictory replies, redirects and 5xx leave delivery uncertain.
A write failure or a lost response also stops delivery because the chat may already
contain the report. The notifier records one outcome with attempt counts and a status
or error class. The record omits the report, URL, server description and exception text.

**Bot commands.** The transport uses 20 seconds for replies and 45 seconds for the
30-second `getUpdates` hold. It records a non-200 status with the redacted description
and a network failure by type. Both raise `BotTransportError` to the bot loop.

#### `http:telegram-sendPhoto` — telegram-bot-api → telegram-notifier

- **Fields.** `chat_id`, `caption` (the rendered report) and a multipart file `photo`:
  the run's screenshot, a PNG, under its own file name.
- **When.** A report with a readable screenshot. An unreadable file, an explicit photo
  refusal or two failed photo connections allow `sendMessage` with the same text if
  time remains. Uncertain photo delivery ends the report immediately.
- **The caption limit.** The Bot API accepts a caption of up to 1024 characters. The
  notifier does not truncate: the report is at most four short lines from a closed
  message catalogue, far under the limit, and a caption the API refused would fall back
  to `sendMessage`.

#### `http:telegram-sendMessage` — telegram-bot-api → telegram-notifier, telegram-bot

- **Fields.** `chat_id` and `text`: the rendered report from the notifier, the reply from
  the bot transport.
- **When.** The notifier sends reports without screenshots and the text fallbacks
  described above. It never retries a refused `sendMessage`. The command transport
  sends one reply per owner's command to the originating chat.

#### `http:telegram-getUpdates` — telegram-bot-api → telegram-bot

- **Fields.** `timeout` (30, the long-poll hold in seconds), `allowed_updates`
  (`["message"]`) and `offset` once an update has been received.
- **Answer.** `{"ok": true, "result": [<update>, ...]}`. An update with a `message` that
  holds a `text` and a `chat.id` is returned to the bot loop; any other update is skipped
  and confirmed by the next `offset`.
- **One poller.** The Bot API serves `getUpdates` to one caller at a time and answers a
  second with 409 Conflict. `telegram-bot` is the service's only caller. No webhook is
  configured.

## Invariants

- The token never reaches a log, a bead comment or a document. This SPEC names only its
  shape.
- No other method is called, and no webhook is configured.
- Tests use `httpx.MockTransport` and a recording Bot API (`tests/support/bot_api.py`).
  The delivery scenarios script connection failures and ambiguous replies to distinguish
  HTTP attempts from messages received. They make no live requests.

## Dependencies

Declared in `.beadloom/_graph/landscape.yml` as contract edges, not derived from
imports: an external system has no code here.

- Produces: `http:telegram-sendMessage` and `http:telegram-sendPhoto` for
  `telegram-notifier`; `http:telegram-getUpdates` and `http:telegram-sendMessage` for
  `telegram-bot`
- Consumes: (none)

## Parent

None: an external system, not part of `horizon-tracker`. The consumers are
`telegram-notifier` and `telegram-bot`.
