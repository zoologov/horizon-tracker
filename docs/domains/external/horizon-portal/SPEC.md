# Horizon portal

The VMware Horizon HTML Access web client and its connection broker, run by the
organisation that owns the desktop. An external system: this repository holds no code of
it and declares only the surface the service reads.

## Source

None in this repository. The node's `source` in `.beadloom/_graph/landscape.yml` is this
file, so the graph has no sourceless node. The portal's address is the setting
`HORIZON_URL`, for example `https://horizon.example.com/portal/webclient/`. The real
address lives only in the GitHub Environment `horizon-vps` and the host's `.env`.

## Specification

### Purpose

The portal is where the attendance record is made: a check-in is an open Blast connection
to the desktop with Windows logged on, and a check-out is Windows ending that session
after sign-out input through the open desktop. The broker's freshly fetched launch-items
list confirms that the session ended. The service reaches the portal only through the
Playwright adapter (`horizon-playwright-client`), headless Chrome walking the same pages
a person walks. The probe reads the client bundle without logging in, and it does so
through the same adapter, called through the `HorizonClient` port.

### Contracts

Three contracts, each declared from both ends in `landscape.yml`. Beadloom compares a
surface only for `amqp` and `graphql`, so the portal's map shows each as a dependency
with a presence verdict. The surface below is the one the code reads.

#### `http:horizon-client-bundle` — horizon-portal → horizon-playwright-client

- **Unauthenticated read.** `client_bundles()` sends `GET <HORIZON_URL>index.html` through
  Playwright's request API: no page opens and no credential is sent. A status other than
  200, or no answer within 30 s, is `PORTAL_UNREACHABLE`. The answer's
  `<script src="….js">` tags are reduced to their file names, and a page that names none
  is `UNEXPECTED`. The probe calls `client_bundles()` through the `HorizonClient` port,
  reports the names as its `portal` check and never reads a portal version. The contract
  therefore sits on the adapter only, as the calendar's does.
- **The markup the adapter's selectors were taken from.** HTML Access 2312.1, bundle
  `app-htmlaccess.4eb7424a56fc03317f06.js`. A new client version can rename any of these,
  and the probe's bundle names are where that shows first.

| What | Route or selector |
|------|-------------------|
| login page | `#/home`, with the fields `#username` and `#password` and the button `#loginButton` |
| desktop tiles | `#/launchitems`. A tile is `li:has(> button[id^='launch-'])`, its title on the launch button |
| tile menu | `button.overflow-button[aria-haspopup]` opens `.content-menu .context-menu-container` |
| log off item | `#menu-item-logoff-btn`, hidden (the `hidden` attribute) when the desktop holds no session |
| dialogs | `#okDialogBtn`, `#cancelDialogBtn`, `.modal-content` for the initial permission |
| desktop | `#/desktop`. The remote surface is a `canvas` or `video` inside `#canvas-container` |

#### `http:horizon-broker-session` — horizon-portal → horizon-playwright-client

The web client talks to the broker. The adapter drives the client and reads the pages,
never a broker document's content.

- **Login.** On `#/home` the adapter types the account into `#username` and `#password`
  and clicks `#loginButton`. The broker accepted the login once the client shows
  `#/launchitems`, and refused it once the error dialog's `#okDialogBtn` is visible
  (`LOGIN_REJECTED`). Neither within 30 s is `UNEXPECTED`.
- **Launch items.** The list of desktops the broker grants the account, one tile per
  desktop. A tile titled with `HORIZON_DESKTOP` that is absent is `DESKTOP_NOT_FOUND`. The
  tile's session state is read from the log off item's `hidden` attribute, on a list
  loaded afresh, because a tile already rendered in the page can retain its last fetched
  state. A desktop whose menu hides the item before sign-out starts is
  `ALREADY_LOGGED_OFF`.
- **Sign-out confirmation.** After Enter the adapter waits to leave `#/desktop` before
  reloading `#/launchitems`. It polls a fresh list while the named desktop has a session.
  Only a present `#menu-item-logoff-btn` with the `hidden` attribute indicates
  `NO_SESSION`. The immediate status check opens that menu again on the confirmed list.
  A missing item, a disconnected client or the words `No Running items` prove nothing
  about the Windows session.
- **Recovery.** The polls and status check share one deadline (60 seconds by default)
  and at most one new login. A stalled route or list, a closed page or a return to
  `#/home` can trigger that login. Recovery reads the list in a new browser context
  without opening the desktop or sending Windows input. A hidden item from a page that
  has returned to login cannot confirm sign-out. An unreadable menu on a live page
  or an expired confirmation deadline yields `LOGOFF_NOT_CONFIRMED`. A missing target
  on a populated list remains `DESKTOP_NOT_FOUND` and a refused login remains
  `LOGIN_REJECTED`.

#### `blast:desktop-session` — horizon-portal → horizon-playwright-client

- **Opening.** A click on the tile's launch button opens `#/desktop`. The client offers
  Fullscreen in a dialog. Morning check-in cancels it. Checkout may grant only a
  single initial offer with the visible title `Fullscreen` and the exact visible
  sentence `Click OK to grant permission for full screen.` after normalizing whitespace.
  The final period is optional. Exactly one visible `.modal-content` must contain
  the unique visible `#okDialogBtn` and `#cancelDialogBtn` controls, labelled `OK` and
  `Cancel`. Both must be enabled and unobstructed at their centres. The adapter checks
  and activates that same OK button in one browser task without requiring a message ID.
  It waits for all visible modal content and controls to hide. Hidden copies can remain.
  The desktop counts as open once a canvas in `#canvas-container` has a non-zero
  size. A 90-second timeout yields `DESKTOP_DID_NOT_OPEN`.
- **The WebSocket.** The Blast session is a WebSocket on a path that starts with `/r/` or
  `/d/`. The adapter records it and logs whether one was seen. It is not a verdict.
- **The hold and the disconnect.** The check-in holds the open desktop for
  `HT_HOLD_SECONDS` (120 s by default) so Windows completes its logon, then closes the
  browser context. Closing it closes the WebSocket: that is the quiet disconnect, and the
  Windows session lives on until the evening's sign-out.
- **Windows sign-out.** If the desktop opens first, checkout waits up to the action
  timeout for a visible modal or either button. An absent, vanished or unrecognised
  offer consumes the only grant opportunity in that attempt. Other dialogs and later
  offers remain Cancel-only. Visible client modals must clear before the adapter
  restores focus to a painted surface and sends Windows input. It reuses an existing
  Windows Run dialog recognised between HTML Access dialog guards by title/body/input geometry
  measured from the production frame captured on 2026-11-25. The
  [adapter specification](../../infrastructure/features/horizon-playwright-client/SPEC.md)
  records the measurements. The input border can be dark or
  chromatic, including the focused field's one-pixel blue borders, which are sampled on
  every row. Otherwise the adapter right-clicks Start at `(20,700)` and left-clicks Run at
  `(85,600)`, scaling both owner-desktop points into the surface bounds.
  After the 2 s Run wait, the adapter cancels any offer and restores focus before
  Ctrl+A and paced `shutdown /l` typing. A temporary browser guard requires each
  key event to target the original surface with no visible client dialog.
  Interruption during selection or typing prevents Enter. After a complete sequence
  the adapter rechecks readiness before and after the evidence screenshot. It
  permits one Enter only if the surface remains the safe target at dispatch.
  A closed page or a route change after dispatch allows read-only broker verification
  under the original deadline. An explicitly blocked Enter ends the attempt. Only the
  fresh broker list can confirm sign-out. The adapter sends no Meta+R or tile-menu
  `kill-session` request.
- **Fresh list.** A Fullscreen dialog on that list is cancelled (Cancel, never OK), even
  when the list already says `No Running items`. The existing morning Cancel-only helper
  runs before the state read. Each overflow click has a 1000 ms actionability bound within
  the existing action budget. If Fullscreen intercepts that click, its specific Playwright
  timeout triggers the same helper again. Both existing dialog buttons must be hidden before
  the adapter retries only the same read-only menu opening. A timeout without a visible
  dialog is not retried. An OK-only or otherwise uncleared dialog blocks the read rather
  than being bypassed. The list's visible text never decides the session state; the tile's
  unchanged `canLogoff`-backed Log Off item remains authoritative.

## Invariants

- CI and development use the local HTML Access fixture (`tests/fixtures/htmlaccess/`).
  Live logins run only on the VPS. The [operator guide](../../../guides/deployment.md)
  describes the separate approval and evidence for a staged check. The probe never logs in.
- The adapter suppresses screenshots during recovery login and the transition to the
  new list. A page capture requires an allowed route and a successful check that both
  login fields are absent. A URL change alone cannot establish that the form has gone.
- Two readings are inferred from the bundle and not measured on a logged-in portal: the
  "desktop is open" signal and the tile's session state (see the
  `horizon-playwright-client` SPEC).

## Dependencies

Declared in `.beadloom/_graph/landscape.yml` as contract edges, not derived from
imports: an external system has no code here.

- Produces: `http:horizon-client-bundle`, `http:horizon-broker-session` and
  `blast:desktop-session` for `horizon-playwright-client`
- Consumes: (none)

## Parent

None: an external system, not part of `horizon-tracker`. The consumer is
`horizon-playwright-client`.
