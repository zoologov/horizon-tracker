"""Exercise report delivery through the CLI with a scripted Telegram endpoint."""

# beadloom:feature=telegram-notifier

from dataclasses import dataclass, field

import httpx
import pytest
from pytest_bdd import given, scenarios, then

from horizon_tracker.infrastructure import telegram
from tests.acceptance.steps.conftest import Scene
from tests.support.bot_api import RecordingBotApi
from tests.support.cli_world import World

scenarios("telegram_delivery.feature")

PHOTO = b"\x89PNG\r\n\x1a\nsuccessful-checkin"


@dataclass
class ScriptedApi(RecordingBotApi):
    """Track submission times separately from the messages that reach the owner."""

    failures: list[type[httpx.TransportError]] = field(default_factory=list)
    attempts: list[tuple[str, float]] = field(default_factory=list)
    elapsed: float = 0
    reply: bytes | None = None

    def monotonic(self) -> float:
        return self.elapsed

    def sleep(self, seconds: float) -> None:
        self.elapsed += seconds

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.attempts.append((request.url.path.rsplit("/", 1)[-1], self.elapsed))
        if self.failures:
            failure = self.failures.pop(0)
            if failure is httpx.ReadTimeout:
                super().__call__(request)  # Delivered before the reply was lost.
            raise failure("simulated delivery failure", request=request)
        response = super().__call__(request)
        return response if self.reply is None else httpx.Response(200, content=self.reply)


@pytest.fixture
def api(scene: Scene, monkeypatch: pytest.MonkeyPatch) -> ScriptedApi:
    api = ScriptedApi()
    scene.bot = api
    monkeypatch.setattr(telegram, "time", api)
    return api


@given("a successful check-in produces a report photo")
def report_photo(scene: Scene) -> None:
    path = scene.root / "desktop.png"
    path.write_bytes(PHOTO)

    def capture(world: World) -> None:
        world.client.success_screenshot = path

    scene.scripts.append(capture)


@given("the first connection to Telegram fails")
def transient_failure(api: ScriptedApi) -> None:
    api.failures = [httpx.ConnectError]


@given("Telegram stays unreachable")
def outage(api: ScriptedApi) -> None:
    api.failures = [httpx.ConnectError, httpx.ConnectTimeout] * 2


@given("Telegram accepts the photo but its reply is lost")
def lost_response(api: ScriptedApi) -> None:
    api.failures = [httpx.ReadTimeout]


@given("Telegram accepts the photo but reports both success and refusal")
def conflicting_reply(api: ScriptedApi) -> None:
    api.reply = b'{"ok":true,"ok":false}'


@then("the service tries the photo again one second later")
def photo_retry(api: ScriptedApi) -> None:
    assert api.attempts == [("sendPhoto", 0), ("sendPhoto", 1)]


@then("the message carries the original report photo")
def received_photo(scene: Scene) -> None:
    assert scene.only_message().photo == PHOTO


@then("the service tries the photo twice and the text twice")
def bounded_retries(api: ScriptedApi) -> None:
    assert api.attempts == [
        ("sendPhoto", 0),
        ("sendPhoto", 1),
        ("sendMessage", 1),
        ("sendMessage", 2),
    ]


@then("the desktop was opened only once")
def single_checkin(scene: Scene) -> None:
    assert scene.ran.client.calls.count("open_desktop") == 1


@then("the service submits only the original photo")
def single_submission(api: ScriptedApi) -> None:
    assert api.attempts == [("sendPhoto", 0)]


@then("the service reports uncertain delivery")
def uncertain(scene: Scene) -> None:
    assert "outcome=uncertain" in scene.outcome.stderr
