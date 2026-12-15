"""Bound the post-Enter broker reads with a controlled clock and scripted Playwright pages."""

# beadloom:feature=horizon-playwright-client

import logging
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import Mock, call

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Locator, Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from horizon_tracker.domain.ports import HorizonClientError
from horizon_tracker.domain.report import Reason
from horizon_tracker.domain.schedule import RunKind
from horizon_tracker.domain.session import SessionState
from horizon_tracker.infrastructure import horizon_playwright as adapter
from tests.support.htmlaccess_portal import (
    DESKTOP,
    FAST,
    PASSWORD,
    USERNAME,
    RecordingArtifacts,
)

PORTAL = "https://fixture.invalid/"


@dataclass
class Clock:
    seconds: float = 5.0

    def monotonic(self) -> float:
        return self.seconds

    def advance(self, milliseconds: int) -> None:
        self.seconds += milliseconds / 1000


def launch_list() -> Mock:
    """The correct tile has a present, hidden Log Off item and no visible dialog."""
    page = Mock(spec=Page)
    page.url = PORTAL + adapter.LAUNCH_ITEMS_ROUTE
    page.is_closed.return_value = False
    control = Mock(spec=Locator)
    control.first = control
    control.locator.return_value = control
    control.get_attribute.return_value = ""
    control.count.return_value = 1
    absent = Mock(spec=Locator)
    absent.count.return_value = 0
    absent.is_visible.return_value = False

    def find(selector: str) -> Mock:
        if selector.endswith(":visible") or selector in (
            adapter.USERNAME_FIELD,
            f"{adapter.USERNAME_FIELD}, {adapter.PASSWORD_FIELD}",
        ):
            return absent
        return control

    page.locator.side_effect = find
    return page


@pytest.fixture
def clock(monkeypatch: pytest.MonkeyPatch) -> Clock:
    clock = Clock()
    monkeypatch.setattr(adapter, "time", clock)
    return clock


@pytest.fixture
def page() -> Mock:
    return launch_list()


@pytest.fixture
def client(
    page: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> adapter.PlaywrightHorizonClient:
    """Bypass rendering guards and observe the key presses the adapter issues."""
    client = adapter.PlaywrightHorizonClient(
        horizon_url=PORTAL,
        username=USERNAME,
        password=PASSWORD,
        chrome_path=None,
        artifacts=RecordingArtifacts(tmp_path),
        run_kind=RunKind.CHECKOUT,
        timeouts=FAST,
    )
    client._page = page
    # The pre-Enter menu still offers Log Off. Only the fresh list hides the control.
    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = [None, ""]
    monkeypatch.setattr(client, "open_desktop", Mock())
    monkeypatch.setattr(adapter, "_largest_surface", Mock(return_value=Mock(spec=Locator)))
    monkeypatch.setattr(client, "_open_windows_run", Mock(return_value=True))
    monkeypatch.setattr(client, "_refocus_ready_surface", Mock(return_value=True))
    return client


@pytest.fixture
def recovered(client: adapter.PlaywrightHorizonClient, monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Fail the test if even a second recovery context is created."""
    fresh = launch_list()

    def new_page() -> Mock:
        assert client._page is not fresh
        client._page = fresh
        return fresh

    monkeypatch.setattr(client, "_new_page", new_page)
    return fresh


def test_a_reload_timeout_leaves_time_for_the_login_and_read(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    clock: Clock,
    recovered: Mock,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def stall(*, timeout: int) -> None:
        clock.advance(timeout)
        raise PlaywrightTimeoutError(f"raw failure {PORTAL} {USERNAME} {PASSWORD}")

    page.reload.side_effect = stall
    recovered.goto.side_effect = lambda *args, **kwargs: clock.advance(250)
    with caplog.at_level(logging.INFO):
        client.log_off(DESKTOP)

    recovered.goto.assert_called_once()
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    assert not recovered.keyboard.press.called
    remaining = FAST.logoff_confirm_ms - page.reload.call_args.kwargs["timeout"]
    assert 0 < remaining < FAST.logoff_confirm_ms
    assert 0 < recovered.goto.call_args.kwargs["timeout"] <= remaining
    remaining -= 250
    control = recovered.locator(adapter.LOGOFF_MENU_ITEM)
    for action in (
        control.fill,
        control.click,
        control.get_attribute,
        control.dispatch_event,
        control.wait_for,
    ):
        assert action.called
        assert all(0 < args.kwargs["timeout"] <= remaining for args in action.call_args_list)
    assert "phase=reload" in caplog.text
    assert "elapsed_ms=" in caplog.text
    assert "outcome=confirmed" in caplog.text
    for private in (PORTAL, USERNAME, PASSWORD, "raw failure"):
        assert private not in caplog.text


def test_hidden_logoff_item_arriving_after_the_budget_cannot_confirm(
    client: adapter.PlaywrightHorizonClient, page: Mock, clock: Clock
) -> None:
    def read_hidden(*args: object, **kwargs: object) -> str | None:
        if not page.reload.called:
            return None
        clock.advance(FAST.logoff_confirm_ms + 1)
        return ""

    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = read_hidden
    with pytest.raises(HorizonClientError) as caught:
        client.log_off(DESKTOP)
    assert caught.value.reason is Reason.LOGOFF_NOT_CONFIRMED
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]


@pytest.mark.parametrize("during_status_read", [False, True])
def test_a_second_loss_of_the_portal_session_never_gets_a_third_login(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    during_status_read: bool,
) -> None:
    page.reload.side_effect = PlaywrightTimeoutError("first list unavailable")
    if during_status_read:
        client.log_off(DESKTOP)
        recovered.is_closed.return_value = True
    else:
        recovered.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.return_value = None
        recovered.reload.side_effect = PlaywrightTimeoutError("the session expired again")

    with pytest.raises(HorizonClientError) as caught:
        if during_status_read:
            client.desktop_status(DESKTOP)
        else:
            client.log_off(DESKTOP)

    assert caught.value.reason is Reason.LOGOFF_NOT_CONFIRMED
    recovered.goto.assert_called_once()
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    assert not recovered.keyboard.press.called


def test_a_stalled_recovery_login_cannot_start_another_credential_action(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    clock: Clock,
) -> None:
    page.reload.side_effect = PlaywrightTimeoutError("first list unavailable")
    username = recovered.locator(adapter.USERNAME_FIELD)
    username.fill.side_effect = lambda *args, **kwargs: clock.advance(FAST.logoff_confirm_ms)

    with pytest.raises(HorizonClientError) as caught:
        client.log_off(DESKTOP)

    assert caught.value.reason is Reason.UNEXPECTED
    assert caught.value.screenshot is None
    assert not recovered.locator(adapter.PASSWORD_FIELD).fill.called
    assert not recovered.locator(adapter.LOGIN_BUTTON).click.called
    assert not recovered.screenshot.called


def test_a_lost_page_on_the_immediate_status_read_can_still_use_the_one_recovery(
    client: adapter.PlaywrightHorizonClient, page: Mock, recovered: Mock
) -> None:
    client.log_off(DESKTOP)
    page.is_closed.return_value = True

    state = client.desktop_status(DESKTOP).state

    assert state is SessionState.NO_SESSION
    recovered.goto.assert_called_once()
    assert not recovered.keyboard.press.called


def test_recovery_awaits_a_tile_when_the_login_form_outlives_the_route_change(
    client: adapter.PlaywrightHorizonClient, page: Mock, recovered: Mock
) -> None:
    """The route changes before the fixture's asynchronous launch-items markup arrives."""
    page.reload.side_effect = PlaywrightTimeoutError("first list unavailable")
    login_form = recovered.locator(adapter.USERNAME_FIELD)
    login_form.count.return_value = 1
    find = recovered.locator.side_effect
    tiles = Mock(spec=Locator)

    def render_tiles(*, timeout: int) -> None:
        assert 0 < timeout <= FAST.logoff_confirm_ms
        login_form.count.return_value = 0

    def find_after_login(selector: str) -> Mock:
        return tiles if selector == adapter.ANY_TILE else find(selector)

    tiles.first.wait_for.side_effect = render_tiles
    recovered.locator.side_effect = find_after_login
    client.log_off(DESKTOP)

    tiles.first.wait_for.assert_called_once()
    assert client.desktop_status(DESKTOP).state is SessionState.NO_SESSION
    recovered.goto.assert_called_once()


def test_optional_photo_timeout_leaves_time_to_recheck_the_session(
    client: adapter.PlaywrightHorizonClient, page: Mock, clock: Clock
) -> None:
    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = [None, "", ""]

    def capture(*, path: Path, timeout: int) -> None:
        if page.reload.called:
            clock.advance(timeout)
            raise PlaywrightTimeoutError("optional capture stalled")

    page.screenshot.side_effect = capture
    assert client.log_off(DESKTOP) is None
    assert client.desktop_status(DESKTOP).state is SessionState.NO_SESSION
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]


@pytest.mark.parametrize("failure", ["timeout", "still_visible", "unreadable"])
def test_the_recovery_form_is_never_photographed_on_the_launch_items_route(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    failure: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    page.reload.side_effect = PlaywrightTimeoutError("first list unavailable")
    recovered.locator(adapter.USERNAME_FIELD).count.return_value = 1
    find = recovered.locator.side_effect
    tiles = Mock(spec=Locator)
    if failure == "timeout":
        tiles.first.wait_for.side_effect = PlaywrightTimeoutError(f"stale login {PASSWORD}")
    elif failure == "unreadable":
        # If reading the page fails, the absence of a visible form has not been established.
        recovered.locator(adapter.USERNAME_FIELD).count.side_effect = PlaywrightTimeoutError(
            f"unreadable page {PASSWORD}"
        )
    recovered.locator.side_effect = lambda selector: (
        tiles if selector == adapter.ANY_TILE else find(selector)
    )

    with pytest.raises(HorizonClientError) as caught:
        client.log_off(DESKTOP)

    assert caught.value.reason is Reason.LOGOFF_NOT_CONFIRMED
    assert caught.value.screenshot is None
    recovered.screenshot.assert_not_called()
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    assert PASSWORD not in caplog.text


@pytest.mark.parametrize("failure", ["credential_field", "unreadable"])
def test_failure_screenshots_require_a_page_free_of_login_controls(
    client: adapter.PlaywrightHorizonClient, page: Mock, failure: str
) -> None:
    fields = page.locator(f"{adapter.USERNAME_FIELD}, {adapter.PASSWORD_FIELD}")
    if failure == "unreadable":
        fields.count.side_effect = PlaywrightTimeoutError("changing page")
    else:
        fields.count.return_value = 1

    error = client._failure(Reason.LOGOFF_NOT_CONFIRMED)

    assert error.screenshot is None
    page.screenshot.assert_not_called()


def test_normal_reload_latency_does_not_force_login_at_the_end_of_active_polling(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    clock: Clock,
) -> None:
    """Each refresh takes 300 ms. The broker continues to report an active session."""
    reload_ms, menu_ms, login_ms = 300, 180, 600
    started = clock.monotonic()

    def refresh(*, timeout: int) -> None:
        clock.advance(min(timeout, reload_ms))
        if timeout < reload_ms:
            raise PlaywrightTimeoutError("not enough time to refresh the list")

    def login(url: str, *, timeout: int) -> None:
        clock.advance(min(timeout, login_ms))
        if timeout < login_ms:
            raise PlaywrightTimeoutError("not enough time to log in")

    def read_active(*args: object, **kwargs: object) -> None:
        if page.reload.called:
            clock.advance(menu_ms)
        # No hidden attribute means Log Off is still offered.

    def wait(timeout: int) -> None:
        if page.reload.called:
            clock.advance(timeout)

    page.reload.side_effect = refresh
    page.wait_for_timeout.side_effect = wait
    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = read_active
    recovered.goto.side_effect = login

    with pytest.raises(HorizonClientError) as caught:
        client.log_off(DESKTOP)

    assert caught.value.reason is Reason.LOGOFF_NOT_CONFIRMED
    assert caught.value.screenshot is not None
    assert page.reload.call_count > 1
    assert clock.monotonic() - started <= FAST.logoff_confirm_ms / 1000
    recovered.goto.assert_not_called()
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]


@pytest.mark.parametrize("phase", ["broker", "status", "poll"])
@pytest.mark.parametrize("loss", ["closed", "expired"])
def test_confirmed_session_loss_restarts_only_the_read(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    clock: Clock,
    phase: str,
    loss: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def lose_page() -> None:
        clock.advance(500)
        if loss == "closed":
            page.is_closed.return_value = True
        else:
            page.url = PORTAL + adapter.LOGIN_ROUTE
        raise PlaywrightError(f"lost {PASSWORD}")

    def read(*args: object, **kwargs: object) -> None:
        if page.reload.called and phase != "poll":
            lose_page()

    def pause(timeout: int) -> None:
        if timeout == FAST.poll_ms:
            lose_page()

    if phase == "status":
        client.log_off(DESKTOP)
    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = read
    page.wait_for_timeout.side_effect = pause
    with caplog.at_level(logging.INFO):
        if phase != "status":
            client.log_off(DESKTOP)
        assert client.desktop_status(DESKTOP).state is SessionState.NO_SESSION

    assert "phase=poll" in caplog.text if phase == "poll" else "phase=logoff_item" in caplog.text
    assert "outcome=session_lost" in caplog.text
    assert PASSWORD not in caplog.text
    recovered.goto.assert_called_once()
    assert 0 < recovered.goto.call_args.kwargs["timeout"] <= FAST.logoff_confirm_ms - 500
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    assert not recovered.keyboard.press.called
    assert isinstance(client.open_desktop, Mock)
    client.open_desktop.assert_called_once_with(DESKTOP)


@pytest.mark.parametrize("fault", ["obstruction", "refusal", "second_loss", "expired_budget"])
def test_a_broken_item_read_does_not_authorise_another_desktop_action(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    clock: Clock,
    fault: str,
) -> None:
    def fail_read(*args: object, **kwargs: object) -> None:
        if not page.reload.called:
            return
        if fault != "obstruction":
            page.is_closed.return_value = True
        if fault == "expired_budget":
            clock.advance(FAST.logoff_confirm_ms)
        raise PlaywrightTimeoutError("item unavailable")

    def lose_again(*args: object, **kwargs: object) -> None:
        recovered.is_closed.return_value = True
        raise PlaywrightError("second page lost")

    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = fail_read
    if fault == "refusal":
        recovered.url = PORTAL + adapter.LOGIN_ROUTE
        recovered.locator(adapter.DIALOG_OK).is_visible.return_value = True
    elif fault == "second_loss":
        recovered.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = lose_again

    with pytest.raises(HorizonClientError) as caught:
        client.log_off(DESKTOP)
    expected = Reason.LOGIN_REJECTED if fault == "refusal" else Reason.LOGOFF_NOT_CONFIRMED
    assert caught.value.reason is expected
    assert recovered.goto.call_count == int(fault in {"refusal", "second_loss"})
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    assert not recovered.keyboard.press.called
    assert isinstance(client.open_desktop, Mock)
    client.open_desktop.assert_called_once_with(DESKTOP)


def test_a_stale_hidden_item_cannot_confirm_status_after_a_silent_login_redirect(
    client: adapter.PlaywrightHorizonClient, page: Mock, recovered: Mock
) -> None:
    """The old menu still answers, but the freshly authenticated list has a session."""
    client.log_off(DESKTOP)

    def stale_item(*args: object, **kwargs: object) -> str:
        page.url = PORTAL + adapter.LOGIN_ROUTE
        return ""

    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = stale_item
    recovered.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.return_value = None

    state = client.desktop_status(DESKTOP).state

    assert state is SessionState.DISCONNECTED
    recovered.goto.assert_called_once()
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    recovered.keyboard.press.assert_not_called()
    assert isinstance(client.open_desktop, Mock)
    client.open_desktop.assert_called_once_with(DESKTOP)


def test_no_initial_offer_consumes_the_grant_without_failing_checkout(
    client: adapter.PlaywrightHorizonClient, page: Mock, caplog: pytest.LogCaptureFixture
) -> None:
    page.url = PORTAL + adapter.DESKTOP_ROUTE
    client._checkout_fullscreen_grant_pending = True
    controls = Mock(spec=Locator)
    controls.first = controls
    controls.wait_for.side_effect = PlaywrightTimeoutError(f"no offer {PASSWORD}")
    page.locator.side_effect = None
    page.locator.return_value = controls

    with caplog.at_level(logging.INFO):
        client._await_checkout_fullscreen(page)

    assert not client._checkout_fullscreen_grant_pending
    assert 0 < controls.wait_for.call_args.kwargs["timeout"] <= FAST.action_ms
    controls.click.assert_not_called()
    page.evaluate.assert_not_called()
    assert PASSWORD not in caplog.text
    assert "initial Fullscreen" in caplog.text


@pytest.mark.parametrize(
    "checks_passed",
    [0, 1, 2, 3],
    ids=["before-select", "after-select", "during-text", "before-enter"],
)
def test_an_interrupted_command_stops_at_the_first_failed_input_check(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    monkeypatch: pytest.MonkeyPatch,
    checks_passed: int,
) -> None:
    surface = Mock(spec=Locator)
    guard = surface.evaluate_handle.return_value
    # Each stage returns a boolean. The final call removes the event listeners.
    guard.evaluate.side_effect = [True] * checks_passed + [False, None]
    monkeypatch.setattr(adapter, "_largest_surface", lambda _: surface)

    with pytest.raises(HorizonClientError) as caught:
        client.log_off(DESKTOP)

    assert caught.value.reason is Reason.LOGOFF_NOT_CONFIRMED
    assert page.keyboard.press.call_args_list == ([call("Control+A")] if checks_passed else [])
    assert page.keyboard.type.call_count == int(checks_passed >= 2)
    assert guard.evaluate.call_args == call("g => g.close()")
    guard.dispose.assert_called_once_with()
    page.reload.assert_not_called()


@pytest.fixture
def dispatch_probe(page: Mock, monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Keep the desktop route after Enter until the last guard check is underway."""
    surface = Mock(spec=Locator)
    monkeypatch.setattr(adapter, "_largest_surface", lambda _: surface)
    probe = Mock()

    def press(key: str) -> None:
        if key == "Enter":
            page.url = PORTAL + adapter.DESKTOP_ROUTE

    def evaluate(expression: str) -> bool:
        if expression == "g => g.sent()":
            return bool(probe())
        return True

    page.keyboard.press.side_effect = press
    surface.evaluate_handle.return_value.evaluate.side_effect = evaluate
    return probe


@pytest.mark.parametrize("transition", ["closed", "list", "login"])
def test_document_loss_during_the_dispatch_probe_only_restarts_broker_reads(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    clock: Clock,
    dispatch_probe: Mock,
    transition: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def lose_document() -> None:
        clock.advance(500)
        if transition == "closed":
            page.is_closed.return_value = True
        else:
            route = adapter.LAUNCH_ITEMS_ROUTE if transition == "list" else adapter.LOGIN_ROUTE
            page.url = PORTAL + route
        raise PlaywrightError(f"execution context gone {PASSWORD}")

    dispatch_probe.side_effect = lose_document
    page.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = [None, "", ""]
    with caplog.at_level(logging.INFO):
        client.log_off(DESKTOP)
        assert client.desktop_status(DESKTOP).state is SessionState.NO_SESSION

    dispatch_probe.assert_called_once_with()
    if transition == "list":
        page.reload.assert_called_once()
        recovered.goto.assert_not_called()
    else:
        recovered.goto.assert_called_once()
        assert 0 < recovered.goto.call_args.kwargs["timeout"] <= FAST.logoff_confirm_ms - 500
    assert PASSWORD not in caplog.text
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    recovered.keyboard.press.assert_not_called()
    assert isinstance(client.open_desktop, Mock)
    client.open_desktop.assert_called_once_with(DESKTOP)


@pytest.mark.parametrize(
    "fault", ["blocked", "blocked-then-closed", "live-error", "late", "missing"]
)
def test_dispatch_probe_cannot_bypass_refusal_or_required_evidence(
    client: adapter.PlaywrightHorizonClient,
    page: Mock,
    recovered: Mock,
    clock: Clock,
    dispatch_probe: Mock,
    fault: str,
) -> None:
    def fail_probe() -> bool:
        if fault != "live-error" and fault != "blocked":
            page.is_closed.return_value = True
        if fault.startswith("blocked"):
            return False
        if fault == "late":
            clock.advance(FAST.logoff_confirm_ms)
        raise PlaywrightError("guard unavailable")

    dispatch_probe.side_effect = fail_probe
    recovered.locator(adapter.LOGOFF_MENU_ITEM).get_attribute.side_effect = PlaywrightTimeoutError(
        "no logoff item"
    )
    with pytest.raises(HorizonClientError) as caught:
        client.log_off(DESKTOP)

    assert caught.value.reason is Reason.LOGOFF_NOT_CONFIRMED
    dispatch_probe.assert_called_once_with()
    page.reload.assert_not_called()
    assert recovered.goto.call_count == int(fault == "missing")
    assert page.keyboard.press.call_args_list == [call("Control+A"), call("Enter")]
    recovered.keyboard.press.assert_not_called()
    assert isinstance(client.open_desktop, Mock)
    client.open_desktop.assert_called_once_with(DESKTOP)
