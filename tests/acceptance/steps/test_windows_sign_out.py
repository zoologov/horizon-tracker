"""Windows Win+X sign-out through the real adapter on the local HTML Access fixture."""

from collections.abc import Iterator
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Locator, Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from pytest_bdd import given, parsers, scenarios, then, when

from horizon_tracker.application.checkout import EveningCheckout
from horizon_tracker.application.windowed_run import WindowedRun
from horizon_tracker.domain.report import Outcome, Reason, RunReport
from horizon_tracker.domain.schedule import RetryPolicy, RunKind, Window
from horizon_tracker.infrastructure.horizon_playwright import PlaywrightHorizonClient
from tests.support.fakes import FakeAbsenceStore, FakeCalendar, FakeClock, FakeNotifier
from tests.support.htmlaccess_portal import (
    FAST,
    FRESH_LIST_CLICK_INTERCEPT_DELAY_MS,
    FRESH_LIST_DIALOG_DELAY_MS,
    INITIAL_FULLSCREEN_DELAY_MS,
    PASSWORD,
    STALL_RECOVERY_TIMEOUTS,
    USERNAME,
    Portal,
    RecordingArtifacts,
    chrome_for_tests,
    offer_fullscreen,
    serve_portal,
    wait_for,
)

RUN_WAIT_MS = 2_000

scenarios("windows_sign_out.feature")


@pytest.fixture
def fixture_portal() -> Iterator[Portal]:
    with serve_portal() as running:
        yield running


@pytest.fixture
def windows_client(
    fixture_portal: Portal, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[PlaywrightHorizonClient]:
    artifacts = RecordingArtifacts(tmp_path / "artifacts")
    artifacts.root.mkdir()
    client = PlaywrightHorizonClient(
        horizon_url=fixture_portal.url,
        username=USERNAME,
        password=PASSWORD,
        chrome_path=chrome_for_tests(),
        artifacts=artifacts,
        run_kind=RunKind.CHECKOUT,
        timeouts=STALL_RECOVERY_TIMEOUTS if fixture_portal.state.stall_first_fresh_list else FAST,
    )
    real_wait = Page.wait_for_timeout
    real_screenshot = Page.screenshot
    real_click = Locator.click
    fresh_list_handled = False

    def wait_then_offer_fullscreen(page: Page, timeout: float) -> None:
        real_wait(page, timeout)
        if timeout == RUN_WAIT_MS and fixture_portal.state.fullscreen_after_run_wait:
            fixture_portal.state.fullscreen_after_run_wait = False
            offer_fullscreen(page, fixture_portal.state, "fullscreen-offered-post-run-wait")

    def screenshot_then_offer_fullscreen(page: Page, *args: Any, **kwargs: Any) -> bytes:
        png = real_screenshot(page, *args, **kwargs)
        if fixture_portal.state.fullscreen_on_pre_enter_screenshot:
            fixture_portal.state.fullscreen_on_pre_enter_screenshot = False
            offer_fullscreen(page, fixture_portal.state, "fullscreen-offered-pre-enter")
        return png

    def click_with_fresh_list_interception(locator: Locator, *args: Any, **kwargs: Any) -> None:
        nonlocal fresh_list_handled
        state = fixture_portal.state
        waiting_for_offer = (
            not fresh_list_handled
            and state.fullscreen_on_fresh_list_delay_ms > 0
            and "windows-sign-out" in state.events
        )
        # A slow browser may cancel the offer before reaching the menu. Observe
        # the real click synchronously, since the fixture records it over HTTP.
        if waiting_for_offer and locator.get_attribute("id") == "cancelDialogBtn":
            real_click(locator, *args, **kwargs)
            fresh_list_handled = True
            return
        # A fast browser can reach the menu before the scheduled offer. Hold
        # only the first click until the real dialog can intercept it.
        if waiting_for_offer and "overflow-button" in (locator.get_attribute("class") or ""):
            fresh_list_handled = True
            locator.page.locator("#logoffDialog").wait_for(state="visible", timeout=1_000)
            try:
                real_click(locator, *args, **kwargs)
            except PlaywrightTimeoutError:
                fixture_portal.state.record("fresh-list-overflow-click-blocked")
                raise
            raise AssertionError("Fullscreen did not intercept the fresh-list overflow click")
        real_click(locator, *args, **kwargs)

    monkeypatch.setattr(Page, "wait_for_timeout", wait_then_offer_fullscreen)
    monkeypatch.setattr(Page, "screenshot", screenshot_then_offer_fullscreen)
    monkeypatch.setattr(Locator, "click", click_with_fresh_list_interception)
    yield client
    client.close()


@given("the fixture portal's desktop has a disconnected session")
def disconnected_session(fixture_portal: Portal) -> None:
    fixture_portal.state.session = "disconnected"
    fixture_portal.state.paint_desktop = "rgb(0, 120, 215)"


@given("the fixture Windows Run dialog is already open at the v1.1.6 production geometry")
def run_already_open(fixture_portal: Portal) -> None:
    fixture_portal.state.run_already_open = True


@given("the fixture offers Fullscreen over the fresh broker list")
def fullscreen_over_fresh_list(fixture_portal: Portal) -> None:
    fixture_portal.state.fullscreen_on_fresh_list = True


@given("the fixture offers Fullscreen asynchronously over the fresh broker list")
def delayed_fullscreen_over_fresh_list(fixture_portal: Portal) -> None:
    fullscreen_over_fresh_list(fixture_portal)
    fixture_portal.state.fullscreen_on_fresh_list_delay_ms = FRESH_LIST_DIALOG_DELAY_MS


@given("the fixture offers Fullscreen beyond the old fresh-list observation window")
def click_intercepting_fullscreen_over_fresh_list(fixture_portal: Portal) -> None:
    fullscreen_over_fresh_list(fixture_portal)
    fixture_portal.state.fullscreen_on_fresh_list_delay_ms = FRESH_LIST_CLICK_INTERCEPT_DELAY_MS


@given("the fixture offers Fullscreen during the post-Run wait")
def fullscreen_after_run_wait(fixture_portal: Portal) -> None:
    fixture_portal.state.fullscreen_after_run_wait = True


@given("the fixture delays its initial Fullscreen permission")
def delayed_initial_fullscreen(fixture_portal: Portal) -> None:
    fixture_portal.state.initial_fullscreen_delay_ms = INITIAL_FULLSCREEN_DELAY_MS


@given("the fixture offers Fullscreen during the pre-Enter screenshot")
def fullscreen_on_pre_enter_screenshot(fixture_portal: Portal) -> None:
    fixture_portal.state.fullscreen_on_pre_enter_screenshot = True


@when(parsers.parse('the Playwright client logs off "{desktop}"'))
def log_off(windows_client: PlaywrightHorizonClient, desktop: str) -> None:
    windows_client.login()
    windows_client.log_off(desktop)


@then("the desktop was opened before Windows signed out")
def opened_before_sign_out(fixture_portal: Portal) -> None:
    events = fixture_portal.state.events
    assert events.index("blast-open") < events.index("windows-sign-out")


@then('Windows received Start right-click, Run, "shutdown /l" and Enter in order')
def mouse_and_keyboard_sign_out(fixture_portal: Portal) -> None:
    sequence = "Win+X@20,700|Run@85,600|shutdown /l|Enter"
    assert f"windows-input:{sequence}" in fixture_portal.state.events


@then('Windows received the existing Run field, "shutdown /l" and Enter in order')
def existing_run_sign_out(fixture_portal: Portal) -> None:
    assert "windows-input:Existing Run|shutdown /l|Enter" in fixture_portal.state.events


@then("no Win+X mouse sequence reached Windows")
def no_winx_sequence(fixture_portal: Portal) -> None:
    assert not [event for event in fixture_portal.state.events if "Win+X@" in event]


@then("the fresh-list Fullscreen offer was cancelled without OK")
def fresh_list_fullscreen_cancelled(fixture_portal: Portal) -> None:
    events = fixture_portal.state.events
    assert wait_for(lambda: "fullscreen-cancelled-fresh-list" in events)
    assert "fullscreen-accepted-fresh-list" not in events


@then("the blocked fresh-list overflow click was retried after Cancel without OK")
def blocked_fresh_list_click_retried(fixture_portal: Portal) -> None:
    events = fixture_portal.state.events
    assert "fresh-list-overflow-click-blocked" in events
    assert wait_for(lambda: "fullscreen-cancelled-fresh-list" in events)
    assert "fullscreen-accepted-fresh-list" not in events


@then("both gap Fullscreen offers were cancelled without OK")
def gap_fullscreen_cancelled(fixture_portal: Portal) -> None:
    events = fixture_portal.state.events
    for offered in ("fullscreen-offered-post-run-wait", "fullscreen-offered-pre-enter"):
        assert offered in events
        later_events = events[events.index(offered) :]
        assert "fullscreen-cancelled" in later_events
        assert "fullscreen-accepted" not in later_events
    assert events.count("fullscreen-accepted") == 1, "the initial grant did not happen once"


@then("the initial Fullscreen permission was granted once before Start and Run input")
def initial_fullscreen_granted_before_windows_input(fixture_portal: Portal) -> None:
    events = fixture_portal.state.events
    assert events.count("fullscreen-accepted") == 1
    granted = events.index("fullscreen-accepted")
    assert events.index("fullscreen-offered-initial") < granted
    assert events.index("desktop-painted") < events.index("fullscreen-offered-initial")
    assert granted < events.index("windows-start-right-click")
    assert granted < events.index("windows-run-click")


@then("the later Fullscreen offer was cancelled without another OK")
def later_fullscreen_cancelled_after_one_grant(fixture_portal: Portal) -> None:
    events = fixture_portal.state.events
    offered = events.index("fullscreen-offered-post-run-wait")
    later_events = events[offered:]
    assert "fullscreen-cancelled" in later_events
    assert "fullscreen-accepted" not in later_events


@then("Windows received Enter exactly once")
def exactly_one_windows_enter(fixture_portal: Portal) -> None:
    enters = [
        event
        for event in fixture_portal.state.events
        if event.startswith("windows-input:") and event.endswith("|Enter")
    ]
    assert len(enters) == 1


@then("no kill-session command reached the broker")
def no_kill_session(fixture_portal: Portal) -> None:
    assert "kill-session" not in fixture_portal.state.events


@then("the desktop has no session on the fixture broker")
def no_session(fixture_portal: Portal) -> None:
    assert fixture_portal.state.session == "none"


@given("the broker stalls the first fresh list after Windows sign-out")
def stall_first_list(fixture_portal: Portal) -> None:
    fixture_portal.state.stall_first_fresh_list = True


@given("the named desktop lacks a logoff item after Windows sign-out")
def missing_control(fixture_portal: Portal) -> None:
    fixture_portal.state.omit_logoff_after_sign_out = True


@when(
    parsers.parse('the evening service has one check-out attempt for "{desktop}"'),
    target_fixture="checkout_report",
)
def one_checkout_attempt(windows_client: PlaywrightHorizonClient, desktop: str) -> RunReport:
    clock = FakeClock(datetime(2026, 12, 15, 17, tzinfo=UTC))
    notifier = FakeNotifier()
    runner = WindowedRun(
        calendar=FakeCalendar(True),
        clock=clock,
        notifier=notifier,
        window=Window(start=time(17), end=time(17, 5)),
        policy=RetryPolicy(max_attempts=1, backoff=timedelta(seconds=20)),
        absences=FakeAbsenceStore(),
    )
    report = EveningCheckout(windows_client, clock, runner, desktop).run()
    assert notifier.sent == [report]
    return report


@then("the check-out succeeds after one recovery login")
def recovered(fixture_portal: Portal, checkout_report: RunReport) -> None:
    assert checkout_report.outcome is Outcome.SUCCEEDED
    events = fixture_portal.state.events
    assert events.count("blast-open") == 1
    assert events.count("login-accepted") == 2
    assert events.index("fresh-list-stalled") < events.index(
        "login-accepted", events.index("blast-open")
    )


@then("the check-out fails without broker confirmation")
def unconfirmed(fixture_portal: Portal, checkout_report: RunReport) -> None:
    assert checkout_report.outcome is Outcome.FAILED
    assert checkout_report.reason is Reason.LOGOFF_NOT_CONFIRMED
    assert fixture_portal.state.events.count("blast-open") == 1


@given("the Fullscreen sentence ends in a period and has no message ID")
def initial_fullscreen_without_message_id(fixture_portal: Portal) -> None:
    fixture_portal.state.initial_dialog_message = "Click OK to grant permission for full screen."
    fixture_portal.state.omit_message_id = True
