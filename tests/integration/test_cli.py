"""Check that a Telegram retry cannot repeat or change a completed checkout."""

# beadloom:service=cli

from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from horizon_tracker.cli import build_notifier
from horizon_tracker.domain.ports import HorizonClientError
from horizon_tracker.domain.report import Reason
from horizon_tracker.domain.session import SessionState
from horizon_tracker.infrastructure import telegram
from tests.support.bot_api import RecordingBotApi
from tests.support.cli_world import World, cli_log_handlers_restored


@pytest.mark.parametrize(
    ("case", "headline", "exit_code", "logins", "logoffs", "method"),
    [
        ("lost_confirmation", "Check-out succeeded", 0, 2, 1, "sendMessage"),
        ("unconfirmed", "Check-out failed", 1, 3, 3, "sendPhoto"),
        ("no_session", "Check-out skipped", 0, 1, 0, "sendMessage"),
    ],
)
def test_checkout_keeps_its_result_when_the_telegram_retry_loses_its_reply(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    case: str,
    headline: str,
    exit_code: int,
    logins: int,
    logoffs: int,
    method: str,
) -> None:
    api = RecordingBotApi()
    submissions: list[str] = []

    def deliver(request: httpx.Request) -> httpx.Response:
        submissions.append(request.url.path.rsplit("/", 1)[-1])
        if len(submissions) == 1:
            raise httpx.ConnectTimeout("connection failed", request=request)
        api(request)
        raise httpx.ReadTimeout("private reply lost", request=request)

    env: dict[str, str | None] = {
        "HORIZON_URL": "https://fixture.invalid/",
        "HORIZON_USERNAME": "fixture-user",
        "HORIZON_PASSWORD": "fixture-password",
        "TELEGRAM_BOT_TOKEN": "123:fixture-token",
        "TELEGRAM_CHAT_ID": "12345678",
        "HT_LANGUAGE": "en",
        "HT_STATE_DIR": str(tmp_path),
    }
    evidence = tmp_path / "unconfirmed.png"
    evidence.write_bytes(b"failure evidence")
    error = HorizonClientError(Reason.LOGOFF_NOT_CONFIRMED, evidence)
    with httpx.Client(transport=httpx.MockTransport(deliver)) as http, cli_log_handlers_restored():
        world = World(
            datetime(2026, 12, 15, 17, tzinfo=UTC),
            state=SessionState.NO_SESSION if case == "no_session" else SessionState.DISCONNECTED,
            delivery=lambda settings: build_notifier(settings, http),
        )
        if case == "lost_confirmation":
            world.client.lose_on("log_off", error)
        elif case == "unconfirmed":
            world.client.fail_on("log_off", error, times=3)
        clock = SimpleNamespace(
            monotonic=lambda: world.clock.now().timestamp(), sleep=world.clock.sleep
        )
        monkeypatch.setattr(telegram, "time", clock)

        result = world.invoke(["checkout", "--force"], env)

    assert result.exit_code == exit_code
    assert world.client.calls.count("login") == logins
    assert world.client.calls.count("log_off") == logoffs
    assert world.clock.sleeps == [30] * (logins - 1) + [1]
    assert submissions == [method, method]
    [message] = api.messages
    assert message.text.splitlines()[0] == headline
    assert message.photo == (b"failure evidence" if case == "unconfirmed" else None)
    assert result.stderr.count("Telegram outcome=uncertain") == 1
    assert "private reply lost" not in result.stderr
