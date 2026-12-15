"""Unit tests for the Telegram notifier, over ``httpx.MockTransport``."""

# beadloom:feature=telegram-notifier

import dataclasses
import logging
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo

import httpx
import pytest

from horizon_tracker.domain.calendar import VerdictSource
from horizon_tracker.domain.messages import Language
from horizon_tracker.domain.ports import Notifier
from horizon_tracker.domain.report import Outcome, Reason, RunReport, render
from horizon_tracker.domain.schedule import RunKind
from horizon_tracker.infrastructure import telegram
from horizon_tracker.infrastructure.telegram import TelegramNotifier

TOKEN = "123456789:AAHsecret-Token_value0123456789abcdefg"
CHAT_ID = "987654321"
PNG = b"\x89PNG\r\n\x1a\nfake-screenshot-bytes"
MOSCOW = ZoneInfo("Europe/Moscow")

SUCCESS = RunReport(
    kind=RunKind.CHECKIN,
    outcome=Outcome.SUCCEEDED,
    at=datetime(2026, 10, 20, 7, 56, 12, tzinfo=MOSCOW),
    verdict_source=VerdictSource.CALENDAR,
)

Handler = Callable[[httpx.Request], httpx.Response]
OK = {"ok": True, "result": {}}


@dataclasses.dataclass
class LocalTime:
    """Only the notifier sees this monotonic clock and its simulated waits."""

    now: float = 321.0
    sleeps: list[float] = dataclasses.field(default_factory=list)

    def monotonic(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


@pytest.fixture(autouse=True)
def clock(monkeypatch: pytest.MonkeyPatch) -> LocalTime:
    clock = LocalTime()
    monkeypatch.setattr(telegram, "time", clock)
    return clock


class BotApi:
    """A recording fake of the Bot API: answers each method as configured."""

    def __init__(self, answers: dict[str, Handler] | None = None) -> None:
        self.requests: list[httpx.Request] = []
        self._answers = answers or {}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        method = request.url.path.rsplit("/", 1)[-1]
        answer = self._answers.get(method)
        return answer(request) if answer else httpx.Response(200, json=OK)

    @property
    def methods(self) -> list[str]:
        return [request.url.path.rsplit("/", 1)[-1] for request in self.requests]


def _notifier(api: BotApi, language: Language = Language.RU) -> TelegramNotifier:
    client = httpx.Client(transport=httpx.MockTransport(api))
    return TelegramNotifier(TOKEN, CHAT_ID, client, language)


def _failure_with_screenshot(path: Path) -> RunReport:
    return dataclasses.replace(
        SUCCESS, outcome=Outcome.FAILED, reason=Reason.DESKTOP_DID_NOT_OPEN, screenshot=path
    )


def _status(code: int, description: str = "") -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            code, json={"ok": False, "error_code": code, "description": description}
        )

    return handler


def _raising(error: type[httpx.TransportError]) -> Handler:
    def handler(request: httpx.Request) -> httpx.Response:
        raise error(f"simulated failure for {request.url}", request=request)

    return handler


@pytest.fixture
def screenshot(tmp_path: Path) -> Path:
    path = tmp_path / "checkin-failed.png"
    path.write_bytes(PNG)
    return path


# --- the text message -----------------------------------------------------------


def test_a_report_without_a_screenshot_goes_out_as_a_text_message() -> None:
    api = BotApi()

    _notifier(api).send(SUCCESS)

    [request] = api.requests
    assert request.method == "POST"
    assert str(request.url) == f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    assert httpx.QueryParams(request.content.decode()) == httpx.QueryParams(
        {"chat_id": CHAT_ID, "text": render(SUCCESS, Language.RU)}
    )


@pytest.mark.parametrize("language", list(Language))
def test_the_text_is_rendered_in_the_language_the_notifier_was_built_with(
    language: Language,
) -> None:
    api = BotApi()

    _notifier(api, language).send(SUCCESS)

    [request] = api.requests
    sent = httpx.QueryParams(request.content.decode())["text"]
    assert sent == render(SUCCESS, language)
    assert sent != render(SUCCESS, *(other for other in Language if other is not language))


# --- the photo ------------------------------------------------------------------


def test_a_report_with_a_screenshot_goes_out_as_a_photo_captioned_with_the_text(
    screenshot: Path,
) -> None:
    api = BotApi()
    report = _failure_with_screenshot(screenshot)

    _notifier(api).send(report)

    [request] = api.requests
    assert str(request.url) == f"https://api.telegram.org/bot{TOKEN}/sendPhoto"
    body = request.content
    assert request.headers["content-type"].startswith("multipart/form-data")
    assert b'name="chat_id"\r\n\r\n' + CHAT_ID.encode() in body
    assert b'name="caption"\r\n\r\n' + render(report, Language.RU).encode() in body
    assert b'name="photo"; filename="checkin-failed.png"' in body
    assert PNG in body


def test_an_unreadable_screenshot_still_delivers_the_text(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    api = BotApi()
    report = _failure_with_screenshot(tmp_path / "never-written.png")

    _notifier(api).send(report)

    assert api.methods == ["sendMessage"]
    assert "screenshot" in caplog.text


def test_a_photo_the_bot_api_rejects_still_delivers_the_text(screenshot: Path) -> None:
    api = BotApi({"sendPhoto": _status(400, "Bad Request: PHOTO_INVALID_DIMENSIONS")})
    report = _failure_with_screenshot(screenshot)

    _notifier(api).send(report)

    assert api.methods == ["sendPhoto", "sendMessage"]
    sent = httpx.QueryParams(api.requests[1].content.decode())["text"]
    assert sent == render(report, Language.RU)


# --- the failures: logged, never raised -----------------------------------------


@pytest.mark.parametrize(
    "answer",
    [
        _status(500, "Internal Server Error"),
        _status(401, "Unauthorized"),
        _status(400, "Bad Request: chat not found"),
        _raising(httpx.ReadTimeout),
    ],
)
def test_a_failed_send_is_logged_and_never_fails_the_run(
    answer: Handler, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.WARNING, logger="horizon_tracker.infrastructure.telegram")
    api = BotApi({"sendMessage": answer})

    _notifier(api).send(SUCCESS)

    assert api.methods == ["sendMessage"]
    assert "sendMessage" in caplog.text


def test_a_refusal_logs_only_the_status_not_the_bot_api_description(
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = BotApi({"sendMessage": _status(403, "Forbidden: bot was blocked by the user")})

    _notifier(api).send(SUCCESS)

    assert "403" in caplog.text
    assert "outcome=refused" in caplog.text
    assert "bot was blocked by the user" not in caplog.text


def test_the_notifier_gives_the_bot_api_a_bounded_time() -> None:
    timeouts: list[dict[str, float | None]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        timeouts.append(request.extensions["timeout"])
        return httpx.Response(200, json=OK)

    # The client itself never times out: the bound must come from the adapter.
    client = httpx.Client(transport=httpx.MockTransport(handler), timeout=None)
    TelegramNotifier(TOKEN, CHAT_ID, client, Language.EN).send(SUCCESS)

    [timeout] = timeouts
    assert set(timeout.values()) == {20.0}


# --- the token stays out of the log ---------------------------------------------


def _every_record_text(caplog: pytest.LogCaptureFixture) -> str:
    """Everything a handler could write: the message, its arguments and any traceback."""
    parts = []
    for record in caplog.records:
        parts.append(record.getMessage())
        parts.append(repr(record.args))
        parts.append(record.exc_text or "")
        if record.exc_info and record.exc_info[1] is not None:
            parts.append(str(record.exc_info[1]))
    return "\n".join(parts)


@pytest.mark.parametrize(
    "answers",
    [
        {},
        {"sendPhoto": _status(400, "Bad Request"), "sendMessage": _status(500)},
        {"sendPhoto": _raising(httpx.ConnectError), "sendMessage": _raising(httpx.ReadTimeout)},
        {"sendPhoto": _status(401, f"Unauthorized: {TOKEN}")},
    ],
    ids=["delivered", "rejected", "network-down", "description-echoes-token"],
)
def test_no_log_record_from_any_logger_carries_the_token_or_the_chat_id(
    answers: dict[str, Handler], screenshot: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)  # every logger, httpx's own request line included
    api = BotApi(answers)

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert caplog.records, "the scenario logged nothing, so the check would be vacuous"
    logged = _every_record_text(caplog)
    assert TOKEN not in logged
    assert TOKEN.split(":", 1)[1] not in logged
    assert CHAT_ID not in logged


def test_httpx_request_lines_still_name_the_bot_method(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="httpx")

    _notifier(BotApi()).send(SUCCESS)

    assert "api.telegram.org" in caplog.text
    assert "sendMessage" in caplog.text


# --- construction ---------------------------------------------------------------


@pytest.mark.parametrize(
    "token", ["", "not-a-token", "123456789:", f"{TOKEN}\n", f" {TOKEN}", "123:abc/../x"]
)
def test_a_malformed_token_is_refused_without_echoing_it(token: str) -> None:
    with pytest.raises(ValueError, match="token") as refused:
        TelegramNotifier(token, CHAT_ID, httpx.Client(), Language.EN)

    if token.strip():
        assert token.strip() not in str(refused.value)


def test_an_empty_chat_id_is_refused() -> None:
    with pytest.raises(ValueError, match="chat"):
        TelegramNotifier(TOKEN, "", httpx.Client(), Language.EN)


def test_the_adapter_satisfies_the_notifier_port() -> None:
    notifier: Notifier = _notifier(BotApi())

    notifier.send(SUCCESS)


# --- one delivery budget per report ---------------------------------------------


def _terminal(caplog: pytest.LogCaptureFixture) -> str:
    [result] = [record for record in caplog.records if record.name == telegram.__name__]
    return result.getMessage()


@pytest.mark.parametrize("failure", [httpx.ConnectError, httpx.ConnectTimeout])
@pytest.mark.parametrize("language", list(Language))
def test_the_photo_retry_reuses_the_rendered_caption_and_original_bytes(
    failure: type[httpx.TransportError],
    language: Language,
    screenshot: Path,
    clock: LocalTime,
    caplog: pytest.LogCaptureFixture,
) -> None:
    report = _failure_with_screenshot(screenshot)

    def recover(request: httpx.Request) -> httpx.Response:
        if len(api.requests) == 1:
            screenshot.write_bytes(b"different photo")
            raise failure("cannot connect")
        return httpx.Response(200, json=OK)

    api = BotApi({"sendPhoto": recover})
    caplog.set_level(logging.INFO)
    with patch.object(telegram, "render", wraps=render) as renderer:
        _notifier(api, language).send(report)

    renderer.assert_called_once_with(report, language)
    assert clock.sleeps == [1]
    assert api.methods == ["sendPhoto", "sendPhoto"]
    for request in api.requests:
        assert PNG in request.content
        assert render(report, language).encode() in request.content
    result = _terminal(caplog)
    assert "outcome=delivered" in result
    assert "method=sendPhoto" in result
    assert "photo_attempts=2 text_attempts=0" in result
    assert "status=200" in result


@pytest.mark.parametrize("with_photo", [True, False])
def test_text_can_recover_after_both_photo_connections_fail_or_without_a_photo(
    with_photo: bool,
    screenshot: Path,
    clock: LocalTime,
    caplog: pytest.LogCaptureFixture,
) -> None:
    report = _failure_with_screenshot(screenshot) if with_photo else SUCCESS
    caplog.set_level(logging.INFO)

    def recover(request: httpx.Request) -> httpx.Response:
        if api.methods.count("sendMessage") == 1:
            raise httpx.ConnectTimeout("cannot connect")
        return httpx.Response(200, json=OK)

    api = BotApi({"sendPhoto": _raising(httpx.ConnectError), "sendMessage": recover})

    _notifier(api).send(report)

    photos = 2 if with_photo else 0
    assert api.methods == ["sendPhoto"] * photos + ["sendMessage"] * 2
    assert clock.sleeps == ([1, 1] if with_photo else [1])
    for request in api.requests[-2:]:
        assert httpx.QueryParams(request.content.decode())["text"] == render(report, Language.RU)
    result = _terminal(caplog)
    assert "outcome=delivered" in result
    assert "method=sendMessage" in result
    assert f"photo_attempts={photos} text_attempts=2" in result


def test_both_methods_exhaust_connections_with_one_final_warning(
    screenshot: Path, caplog: pytest.LogCaptureFixture
) -> None:
    api = BotApi(
        {"sendPhoto": _raising(httpx.ConnectError), "sendMessage": _raising(httpx.ConnectTimeout)}
    )
    caplog.set_level(logging.INFO)

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto", "sendPhoto", "sendMessage", "sendMessage"]
    result = _terminal(caplog)
    assert "outcome=unavailable" in result
    assert "photo_attempts=2 text_attempts=2" in result
    assert "ConnectTimeout" in result
    assert caplog.records[-1].levelno == logging.WARNING


def test_a_slow_photo_consumes_the_same_budget_as_the_text_retry(
    clock: LocalTime,
    screenshot: Path,
) -> None:
    def slow_connection(request: httpx.Request) -> httpx.Response:
        # HTTPX bounds individual phases. A complete call can last longer than 20s.
        clock.now += 41.0
        raise httpx.ConnectTimeout("connection timed out")

    api = BotApi({"sendPhoto": slow_connection, "sendMessage": _raising(httpx.ConnectError)})

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto", "sendPhoto", "sendMessage", "sendMessage"]
    for request, remaining in zip(api.requests, (20, 20, 7, 6), strict=True):
        assert set(request.extensions["timeout"].values()) == {remaining}


@pytest.mark.parametrize("elapsed", [89.0, 90.0, 102.0])
def test_a_retry_needs_time_for_the_full_backoff_and_a_new_send(
    elapsed: float,
    clock: LocalTime,
    screenshot: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def slow_connection(request: httpx.Request) -> httpx.Response:
        clock.now += elapsed
        raise httpx.ConnectError("connection failed")

    api = BotApi({"sendPhoto": slow_connection})

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto"]
    assert clock.sleeps == []
    assert "outcome=deadline" in _terminal(caplog)


def test_a_late_wakeup_cannot_start_a_retry_or_fallback(
    clock: LocalTime,
    screenshot: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    api = BotApi({"sendPhoto": _raising(httpx.ConnectError)})
    monkeypatch.setattr(clock, "sleep", lambda seconds: setattr(clock, "now", clock.now + 90))

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto"]


def test_a_late_refusal_cannot_start_the_text_fallback(
    clock: LocalTime,
    screenshot: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def slow_refusal(request: httpx.Request) -> httpx.Response:
        clock.now += 90
        return _status(400)(request)

    api = BotApi({"sendPhoto": slow_refusal})

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto"]
    result = _terminal(caplog)
    assert "outcome=deadline" in result
    assert "photo_attempts=1 text_attempts=0" in result


# --- uncertain deliveries stop the entire report --------------------------------


@pytest.mark.parametrize("with_photo", [True, False])
@pytest.mark.parametrize(
    "failure",
    [
        httpx.WriteError,
        httpx.WriteTimeout,
        httpx.ReadError,
        httpx.ReadTimeout,
        httpx.RemoteProtocolError,
        httpx.PoolTimeout,
    ],
)
def test_only_connection_errors_are_retried(
    failure: type[httpx.TransportError],
    with_photo: bool,
    screenshot: Path,
    clock: LocalTime,
    caplog: pytest.LogCaptureFixture,
) -> None:
    method = "sendPhoto" if with_photo else "sendMessage"
    report = _failure_with_screenshot(screenshot) if with_photo else SUCCESS
    api = BotApi({method: _raising(failure)})

    _notifier(api).send(report)

    assert api.methods == [method]
    assert clock.sleeps == []
    result = _terminal(caplog)
    assert "outcome=uncertain" in result
    assert failure.__name__ in result


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (200, b"no json"),
        (200, b"[]"),
        (200, b"{}"),
        (200, b'{"ok": 1}'),
        (200, b'{"ok":true,"ok":false}'),
        (200, b'{"ok":false,"ok":true}'),
        (200, b'{"ok":false,"ok":false}'),
        (200, b'{"ok":true,"ok":true}'),
        (400, rb'{"ok":true,"\u006fk":false}'),
        (400, b'{"ok":false,"description":"a","description":"b"}'),
        (200, b'{"ok":false,"result":{"message_id":1}}'),
        (200, b'{"ok":true,"error_code":400}'),
        (400, b'{"ok":false,"error_code":NaN}'),
        (204, b""),
        (400, b'{"ok": true}'),
        (500, b"internal error"),
        (502, b'{"ok": false}'),
    ],
)
def test_an_ambiguous_server_answer_never_triggers_a_second_submission(
    status: int,
    body: bytes,
    screenshot: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)
    api = BotApi({"sendPhoto": lambda request: httpx.Response(status, content=body)})

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto"]
    result = _terminal(caplog)
    assert "outcome=uncertain" in result
    assert f"status={status}" in result


def test_an_http_redirect_cannot_repost_a_private_report(
    screenshot: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def redirect(request: httpx.Request) -> httpx.Response:
        return httpx.Response(307, headers={"Location": "https://example.invalid/redirect"})

    api = BotApi({"sendPhoto": redirect})
    with httpx.Client(transport=httpx.MockTransport(api), follow_redirects=True) as client:
        TelegramNotifier(TOKEN, CHAT_ID, client, Language.EN).send(
            _failure_with_screenshot(screenshot)
        )

    assert api.methods == ["sendPhoto"]
    assert "outcome=uncertain" in _terminal(caplog)


@pytest.mark.parametrize("status", [200, 400, 403, 429])
def test_an_explicit_refusal_skips_the_retry_but_preserves_text_fallback(
    status: int,
    screenshot: Path,
    clock: LocalTime,
    caplog: pytest.LogCaptureFixture,
) -> None:
    api = BotApi({"sendPhoto": _status(status), "sendMessage": _status(403)})
    caplog.set_level(logging.INFO)

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto", "sendMessage"]
    assert clock.sleeps == []
    result = _terminal(caplog)
    assert "outcome=refused" in result
    assert "photo_attempts=1 text_attempts=1" in result
    assert "status=403" in result


def test_raw_errors_responses_and_urls_never_reach_a_log(
    screenshot: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    report = _failure_with_screenshot(screenshot)
    caption = render(report, Language.RU)
    private = f"{TOKEN} {CHAT_ID} {screenshot} {caption} {PNG!r}"

    def broken(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"{request.url} {private}") from OSError(private)

    def refusal(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            json={"ok": False, "description": private},
            extensions={"reason_phrase": b"private server text"},
        )

    api = BotApi({"sendPhoto": broken, "sendMessage": refusal})

    _notifier(api).send(report)

    logged = _every_record_text(caplog)
    assert "status=403" in _terminal(caplog)
    assert all(record.exc_info is None for record in caplog.records)
    for value in (
        TOKEN,
        CHAT_ID,
        screenshot.name,
        caption,
        "fake-screenshot-bytes",
        "private server text",
        "https://",
        "simulated failure",
    ):
        assert value not in logged


def test_a_duplicate_field_after_a_connection_retry_stops_photo_delivery(
    screenshot: Path, clock: LocalTime, caplog: pytest.LogCaptureFixture
) -> None:
    """A contradictory reply on the second attempt cannot authorise a text fallback."""

    def recover(request: httpx.Request) -> httpx.Response:
        if len(api.requests) == 1:
            raise httpx.ConnectTimeout("unavailable", request=request)
        return httpx.Response(200, content=b'{"ok":false,"parameters":{"x":1,"x":2}}')

    api = BotApi({"sendPhoto": recover})
    caplog.set_level(logging.INFO)

    _notifier(api).send(_failure_with_screenshot(screenshot))

    assert api.methods == ["sendPhoto", "sendPhoto"]
    assert clock.sleeps == [1]
    result = _terminal(caplog)
    assert "outcome=uncertain" in result
    assert "photo_attempts=2 text_attempts=0" in result
