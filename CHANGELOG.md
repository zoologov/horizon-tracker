# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). What the
version number promises, and which change raises which part of it, is stated in
[`docs/guides/releasing.md`](docs/guides/releasing.md).

## [Unreleased]

## [1.1.7] - 2026-12-15

This patch fixes evening Windows sign-out and Telegram report delivery while keeping
the CLI, settings and deployment contract unchanged.

### Added

- Operators can install optional host checks and encrypted backups of the absence
  book using the instructions in `deploy/ops`. These tools are installed separately.

### Changed

- The release workflow retries the read-only SSH preflight on transport failures,
  reuses the verified connection and can use a verified commit already on the host
  when GitHub is unreachable. The public deployment summary omits absence details.

### Fixed

- Evening check-out recognises the initial Fullscreen prompt even when its message
  has no ID or ends in a period. It verifies dismissal and keyboard focus before
  sending Windows input. Later prompts are cancelled.
- If the portal stops responding after Enter, check-out can sign in to the portal
  once more to read a fresh session list within the 60-second confirmation window.
  This recovery does not reopen the desktop or repeat the sign-out command.
- Telegram reports retry once per method on connection failures before transmission.
  An unsent photo can fall back to text. If delivery is uncertain, the notifier stops
  to avoid duplicates and records the outcome without logging the report.

## [1.1.6] - 2026-11-25

`1.1.6` is a patch: it reuses an already-open Windows Run dialog during evening check-out,
and the public surface does not change.

### Fixed

- **An existing Run dialog.** The adapter now recognises the Run window through guarded
  remote-frame geometry, refocuses its input and types `shutdown /l` directly without opening
  Win+X again. A plain desktop still uses the proven scaled Start right-click → **Выполнить**
  path. This covers the state left by previous diagnostics and manual use.

## [1.1.5] - 2026-11-25

`1.1.5` is a patch: it performs the evening sign-out through the Windows Win+X Run dialog,
and the public surface does not change.

### Fixed

- **Windows sign-out through Win+X.** The adapter right-clicks Start, chooses **Выполнить**,
  replaces the field with `shutdown /l` and presses Enter once, with painted/dialog guards,
  focus restoration and a pre-Enter screenshot. This replaces the unreliable `Meta+R` path and
  is confirmed by a staged live run that ended the Windows session.

## [1.1.4] - 2026-11-24

`1.1.4` is a patch: it stops a uniform gray canvas repaint from passing as a ready Windows
desktop, and the public surface does not change.

### Fixed

- **Desktop paint readiness.** The v1.1.3 staged screenshots showed that the brightness-only
  check accepted a uniform light-gray frame and sent **Win+R** before the real desktop existed.
  Readiness now also requires luminance variation across sampled cells or chroma within a cell,
  so keyboard input waits for actual desktop content.

## [1.1.3] - 2026-11-24

`1.1.3` is a patch: it waits for the Windows Run dialog before typing the sign-out command,
and the public surface does not change.

### Fixed

- **Run dialog readiness.** The v1.1.2 live check-out focused the WebMKS surface but typed
  immediately after **Win+R**, before the real Run dialog was ready. The adapter now waits two
  seconds and types `shutdown /l` at 50 ms per key before **Enter**. A delayed-Run fixture
  reproduces the lost input, and screenshot-skip diagnostics now name closed or missing pages
  and disallowed routes without exposing the login page.

## [1.1.2] - 2026-11-23

`1.1.2` is a patch: it delivers the evening sign-out keys to the focused WebMKS desktop
surface, and the public surface does not change.

### Fixed

- **Windows keyboard delivery.** The v1.1.1 live check-out left focus on the desktop's launch
  button, so WebMKS did not receive **Win+R** and every attempt ended with
  `logoff_not_confirmed`. The adapter now clicks the painted remote surface before sending
  **Win+R**, `shutdown /l` and **Enter**. A WMKS-scoped fixture reproduces the missing-focus
  failure and verifies the corrected order.

## [1.1.1] - 2026-11-23

`1.1.1` is a patch: the evening check-out performs a real Windows sign-out, and the CI
portability fixes change no public surface.

### Fixed

- **Evening check-out.** The service opens the desktop over Blast, waits for a painted,
  dialog-free surface, sends **Win+R**, `shutdown /l` and **Enter**, and confirms through a
  fresh broker answer that no session remains. The previous tile-menu `kill-session` path did
  not record the Windows logoff expected by the attendance system.
- **CI on current runners.** ShellCheck recognises the mutation cleanup's indirect `EXIT` trap,
  and systemd unit verification ignores only diagnostics attributed to the runner's own unit
  files; diagnostics about this repository's units and unattributed output remain fatal.

## [1.1.0] - 2026-10-24

`1.1.0` is a minor release: the public surface gains the `horizon bot` command, the `horizon-bot.service` unit, the `HT_STATE_DIR` setting and the probe's `absences:` line, and nothing on it is removed or renamed.

### Added

- **Absences through the bot.** The owner enters a vacation, a sick leave or a day off in
  the report chat with text commands to the bot: `/add <kind> <from>[-<to>]`, `/list`,
  `/edit <id> [<kind>] <from>[-<to>]`, `/del <id>` and `/help`. The kinds are `vacation`,
  `sick` and `dayoff` (or `отпуск`, `больничный`, `отгул`), and the dates are `03.11`,
  `03.11.2026` or `2026-11-03`. The bot answers in `HT_LANGUAGE`, serves only
  `TELEGRAM_CHAT_ID` and ignores every other chat without logging its text. Overlapping
  absences are refused, and an id is never reused. A run on a day an absence covers is
  skipped without asking the calendar. An absence for today entered once today's check-in
  range has begun starts tomorrow, and the reply says so.
- **`horizon bot`.** The command that long-polls the bot and answers the owner until it is
  stopped; Ctrl-C or `systemctl stop` exits 0.
- **`horizon-bot.service`.** A fifth systemd unit runs `horizon bot` as `horizon`, with
  `Restart=always`. Every release enables and restarts it, so the bot runs from the first
  deploy on, before the timers are enabled. It is the bot's only `getUpdates` caller.
- **The state directory.** `HT_STATE_DIR` (default `/opt/horizon-tracker/state`, created
  0700 by `deploy/bootstrap.sh`) holds `absences.json`, written atomically with mode 0600
  outside the checkout, so the absences survive every deploy, restart and reboot.
- **The probe's `absences:` line.** `horizon probe` reads the absences file and prints
  `absences: ok - <n> current or upcoming[, <m> finished], next: <kind> <days>` (or
  `none ahead`, or `none`). A file it cannot read fails the probe, and with it the deploy's
  smoke.
- **The landscape.** The six external systems the service is bound to and their contracts
  are declared in the architecture graph, and the portal's landscape page draws them as a
  map. Each external system has a SPEC that states its surface in words.

### Changed

- **One notice for a skipped day.** A day skipped by the calendar (a weekend or a holiday)
  or by an absence is reported once, by the morning run. The notice has no
  `Time: …, planned for …` line, and the evening run of that day sends nothing. An absence
  skip names its kind and days: `Reason: vacation (03.11–14.11)`.
- **The calendar line.** Every report names its source as `Production calendar: isdayoff.ru`
  (`Производственный календарь: isdayoff.ru`), or
  `Production calendar: unavailable, the Mon–Fri rule decided` for the weekday fallback.

### Fixed

- **Check-in photograph without a client dialog.** The HTML Access "Fullscreen" dialog is
  dismissed (Cancel, never OK) before the check-in photograph, and the photograph is
  checked again after the frame is taken. A dialog that cannot be dismissed leaves the
  check-in a text success.
- **The paint check.** Whether the desktop has painted is read from the element screenshot
  decoded in the page, not from a live WebGL readback, which counted 0 lit cells on a
  canvas without `preserveDrawingBuffer`.
- **The Beadloom guard hook** is restored to its generated form.

## [1.0.1] - 2026-10-22

`1.0.1` is a patch: the morning check-in photograph changes, and the public surface does not.

### Fixed

- **Check-in photograph.** The morning check-in photographed the desktop as soon as the canvas had a size, before Windows had finished logging on, so the Telegram photo was a black screen. It now holds the desktop, then photographs the first non-blank frame of the remote surface while the session is still open. A surface that stays blank sends the text report and no photo. The time in the report stays the moment the desktop opened. Check-out still photographs the launch list.

## [1.0.0] - 2026-10-21

The first release is `1.0.0` and not `0.x`, because the service has run in production on its
host since its first deploy and its public surface (the `horizon` command, the environment
variables and the deploy contract) is already in use.

### Added

- **Morning check-in.** `horizon checkin` logs in to the portal through VMware Horizon HTML
  Access, opens the configured desktop (`HORIZON_DESKTOP`), holds it for `HT_HOLD_SECONDS`
  so that Windows logs on and the logon is recorded on the virtual machine, then
  disconnects quietly: the Windows session keeps running.
- **Evening check-out.** `horizon checkout` reconnects to the portal, logs the Windows
  session off from the desktop's menu and confirms on the broker's answer that the session
  ended.
- **Working days.** Every run asks the isdayoff.ru production calendar whether the day is a
  working day; when the calendar does not answer, Monday to Friday decides.
- **Moments drawn per date.** The check-in moment is drawn inside `HT_CHECKIN_RANGE`, and
  the check-out moment `HT_SESSION_LENGTH_MINUTES` later plus up to
  `HT_SESSION_EXTRA_MAX_MINUTES`, clipped into `HT_CHECKOUT_RANGE`. The draw is
  deterministic for a date and a seed (`HT_JITTER_SEED`), so the morning and the evening
  runs agree without shared state.
- **Telegram report.** Every run sends one report through a Telegram bot: what happened,
  when, which calendar rule decided and why, with a screenshot of the step when there is
  one. A screenshot is never taken on the login page, and no report carries a credential.
- **Language.** `HT_LANGUAGE` (`en` by default, or `ru`) picks the language of the
  notification, `horizon probe`, a dry run and a configuration error; logs stay English.
- **Diagnostics.** `horizon probe` checks the settings, the portal, the calendar and Chrome
  without logging in and prints the day's drawn moments. `--dry-run` on `checkin` and
  `checkout` prints a run's plan without touching the portal, and `--force` runs at once,
  without the wait, the window or the calendar.
- **systemd units.** `horizon-checkin.timer` and `horizon-checkout.timer` fire at the start
  of their ranges, and their oneshot services run as the `horizon` user from
  `/opt/horizon-tracker`; `deploy/bootstrap.sh` prepares a host once.
- **Deploy.** A deploy job in the GitHub Environment `horizon-vps` updates the clone on the
  host, writes `/opt/horizon-tracker/.env` (0600) from the Environment's secrets and
  variables, installs the units and ends with a `horizon probe` smoke on the host.
- **Release flow on tags.** A tag `vX.Y.Z` on `main` starts the Release workflow: it verifies
  the tag against `pyproject.toml` and `CHANGELOG.md`, runs CI on the tagged commit,
  deploys, publishes a GitHub Release with the version's `CHANGELOG.md` section as its notes
  and the wheel and the sdist as assets, and publishes the Beadloom architecture portal to
  GitHub Pages.
- **Three workflows, one per event.** `ci.yml` runs on a pull request and on a push to `main`
  (lint, types, workflow lint, tests, the architecture gate, `ci-ok`, and on a pull request the
  mutation of the domain functions it changed); `release.yml` runs on a release tag;
  `mutation.yml` runs the weekly mutation sample. Every action is pinned to a commit SHA, and
  Dependabot proposes the updates weekly.
- **One version source.** `horizon --version` prints the version `pyproject.toml` declares.

[Unreleased]: https://github.com/zoologov/horizon-tracker/compare/v1.1.7...HEAD
[1.1.7]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.7
[1.1.6]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.6
[1.1.5]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.5
[1.1.4]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.4
[1.1.3]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.3
[1.1.2]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.2
[1.1.1]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.1
[1.1.0]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.1.0
[1.0.1]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.0.1
[1.0.0]: https://github.com/zoologov/horizon-tracker/releases/tag/v1.0.0
