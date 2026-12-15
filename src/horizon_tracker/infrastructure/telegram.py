"""Delivers run reports to the owner's Telegram chat through the Bot API.

A report goes out as a photo with a caption or as text. Only failed connections
are retried. Once Telegram may have received a report, delivery stops. Notification
failures are logged without raising or changing the outcome of the run.

The bot token sits in the path of every Bot API URL, so it is kept out of the log on
both sides. Report diagnostics omit URLs, exception messages and server text. The
``httpx`` filter also masks tokens in the command bot's own request lines. That
token discipline (``BOT_API_URL``, ``check_bot_token``, ``redact_token``,
``mask_token_in_httpx_log``, ``bot_api_description``) is public because the bot transport
(``telegram_bot``) calls the same API with the same token and imports it from here.
"""

# beadloom:domain=infrastructure
# beadloom:feature=telegram-notifier

import logging
import re
import time
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Literal

import httpx

from horizon_tracker.domain.messages import Language
from horizon_tracker.domain.report import RunReport, render

logger = logging.getLogger(__name__)

BOT_API_URL = "https://api.telegram.org/bot{token}/{method}"
TIMEOUT_SECONDS = 20.0  # HTTPX applies this limit separately to each phase.
_DELIVERY_SECONDS = 90.0
_RETRY_DELAY_SECONDS = 1.0
_MAX_ATTEMPTS = 2

_REPORT_METHOD: ContextVar[str | None] = ContextVar("telegram_report_method", default=None)

_TOKEN_SHAPE = re.compile(r"\d+:[A-Za-z0-9_-]+")
_TOKEN_IN_BOT_URL = re.compile(r"(api\.telegram\.org/bot)[^/\s\"']+")
_MASK = "<token>"


class _BotUrlTokenFilter(logging.Filter):
    """Masks the token in any Bot API URL a log record mentions; drops no record."""

    def filter(self, record: logging.LogRecord) -> bool:
        # HTTPX includes the URL and the server-controlled reason in its request line.
        if method := _REPORT_METHOD.get():
            record.msg, record.args = "HTTP Request: POST api.telegram.org %s", (method,)
            return True
        message = record.getMessage()
        masked = _TOKEN_IN_BOT_URL.sub(rf"\1{_MASK}", message)
        if masked != message:
            record.msg, record.args = masked, ()
        return True


_HTTPX_FILTER = _BotUrlTokenFilter()


def mask_token_in_httpx_log() -> None:
    """Attach the masking filter to the ``httpx`` logger once per process."""
    httpx_logger = logging.getLogger("httpx")
    if _HTTPX_FILTER not in httpx_logger.filters:
        httpx_logger.addFilter(_HTTPX_FILTER)


_Outcome = Literal["delivered", "unavailable", "refused", "uncertain", "unreadable", "deadline"]


@dataclass(frozen=True)
class _Delivery:
    """The result of one Bot API method, with only log-safe evidence."""

    outcome: _Outcome
    attempts: int
    detail: str


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject repeated JSON keys before the decoder can silently keep the last verdict."""
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("duplicate JSON field")
    return fields


def _invalid_constant(value: str) -> None:
    """The default decoder accepts NaN and infinities outside the JSON grammar."""
    raise ValueError("invalid JSON number")


def _response_outcome(response: httpx.Response) -> _Outcome:
    """Only a positive acknowledgement or an explicit refusal settles delivery."""
    if response.status_code != httpx.codes.OK and not response.is_client_error:
        return "uncertain"
    try:
        body = response.json(object_pairs_hook=_unique_fields, parse_constant=_invalid_constant)
    except (ValueError, RecursionError):
        return "uncertain"
    if not isinstance(body, dict):
        return "uncertain"
    if body.get("ok") is False and "result" not in body:
        return "refused"
    if (
        body.get("ok") is True
        and "error_code" not in body
        and response.status_code == httpx.codes.OK
    ):
        return "delivered"
    return "uncertain"


def _log_delivery(photo: _Delivery | None, text: _Delivery | None) -> None:
    """Emit one result for the report, including the reason for a text fallback."""
    final = text or photo
    assert final is not None
    fallback = f" screenshot={photo.outcome} photo_{photo.detail}" if photo and text else ""
    level = logging.INFO if final.outcome == "delivered" and not fallback else logging.WARNING
    logger.log(
        level,
        "Telegram outcome=%s method=%s photo_attempts=%d text_attempts=%d %s%s",
        final.outcome,
        "sendMessage" if text else "sendPhoto",
        photo.attempts if photo else 0,
        text.attempts if text else 0,
        final.detail,
        fallback,
    )


class TelegramNotifier:
    """Sends each run report to one chat as the bot it was built with, in its language."""

    def __init__(self, token: str, chat_id: str, client: httpx.Client, language: Language) -> None:
        check_bot_token(token)
        if not chat_id.strip():
            raise ValueError("Telegram chat id is empty")
        self._token = token
        self._chat_id = chat_id
        self._client = client
        self._language = language
        mask_token_in_httpx_log()

    def send(self, report: RunReport) -> None:
        """Send one rendered report within a shared photo and text budget."""
        deadline = time.monotonic() + _DELIVERY_SECONDS
        text = render(report, self._language)
        photo = None
        if report.screenshot is not None:
            try:
                content = report.screenshot.read_bytes()
            except OSError as error:
                photo = _Delivery("unreadable", 0, f"error={type(error).__name__}")
            else:
                files = {"photo": (report.screenshot.name, content)}
                photo = self._call("sendPhoto", deadline, {"caption": text}, files)
                if photo.outcome not in {"unavailable", "refused"}:
                    _log_delivery(photo, None)
                    return
        message = self._call("sendMessage", deadline, {"text": text})
        _log_delivery(photo, message)

    def _call(
        self,
        method: str,
        deadline: float,
        fields: dict[str, str],
        files: dict[str, tuple[str, bytes]] | None = None,
    ) -> _Delivery:
        """Retry only a failed connection, before any report bytes could be sent."""
        url = BOT_API_URL.format(token=self._token, method=method)
        data = {"chat_id": self._chat_id, **fields}
        attempts = 0
        while (remaining := deadline - time.monotonic()) > 0:
            attempts += 1
            marker = _REPORT_METHOD.set(method)
            try:
                response = self._client.post(
                    url,
                    data=data,
                    files=files,
                    timeout=min(TIMEOUT_SECONDS, remaining),
                    follow_redirects=False,
                )
            except (httpx.ConnectError, httpx.ConnectTimeout) as error:
                detail = f"error={type(error).__name__}"
                if attempts == _MAX_ATTEMPTS:
                    return _Delivery("unavailable", attempts, detail)
                if deadline - time.monotonic() <= _RETRY_DELAY_SECONDS:
                    return _Delivery("deadline", attempts, detail)
            except httpx.HTTPError as error:
                return _Delivery("uncertain", attempts, f"error={type(error).__name__}")
            else:
                return _Delivery(
                    _response_outcome(response), attempts, f"status={response.status_code}"
                )
            finally:
                _REPORT_METHOD.reset(marker)
            time.sleep(_RETRY_DELAY_SECONDS)
        return _Delivery("deadline", attempts, "error=TimeoutError")


def check_bot_token(token: str) -> None:
    """Refuse a token not shaped ``<bot id>:<secret>``, without echoing it."""
    if not _TOKEN_SHAPE.fullmatch(token):
        raise ValueError("Telegram bot token is malformed: expected <bot id>:<secret>")


def redact_token(text: str, token: str) -> str:
    """``text`` with every occurrence of ``token`` masked, for a line about to be logged."""
    return text.replace(token, _MASK)


def bot_api_description(response: httpx.Response) -> str:
    """The Bot API's own explanation of a failure, or a placeholder when it gave none."""
    try:
        payload = response.json()
    except ValueError:
        return "(no description)"
    description = payload.get("description") if isinstance(payload, dict) else None
    return str(description) if description else "(no description)"
