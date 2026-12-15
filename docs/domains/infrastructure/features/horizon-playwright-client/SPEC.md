# Horizon Playwright client

The `HorizonClient` port over Playwright and the system Chrome: drives the VMware
Horizon HTML Access web client headless and takes screenshots, of a success and of a
failure, only after the login page.

## Source

`src/horizon_tracker/infrastructure/horizon_playwright.py`

## Specification

### Purpose

The accounting system sees a Windows logon only when a real client opens the desktop
over Blast. This adapter walks the HTML Access web client the way a person does, in
headless Chrome, and reports every failure as a `Reason` from the report vocabulary.

### How it works

The path is `#/home` (login) → `#/launchitems` (desktop tiles) → `#/desktop` (the
Blast canvas). One instance serves one run. The browser starts on the first call that
needs it, and each `login` opens a fresh browser context on it.

| Method | What it does | Reason on failure |
|--------|--------------|-------------------|
| `login()` | opens `#/home`, fills `#username` and `#password`, clicks `#loginButton`, then polls: `#/launchitems` means accepted, a visible `#okDialogBtn` means rejected | `PORTAL_UNREACHABLE` (the page does not load), `LOGIN_REJECTED`, `UNEXPECTED` (no verdict in time) |
| `desktop_status(name)` | Returns `CONNECTED` for this client's open desktop. Otherwise it reads Log Off from the named tile. The immediate check-out read repeats that menu check under the same confirmation deadline. | `DESKTOP_NOT_FOUND`, `UNEXPECTED`, `LOGOFF_NOT_CONFIRMED` during confirmation, or the reasons of `login()` |
| `open_desktop(name)` | Launches the tile. Morning uses Cancel only. During `log_off`, the initial offer can qualify for a single grant. Logs whether a Blast WebSocket was seen, takes no success photograph and returns `None`. | `DESKTOP_DID_NOT_OPEN` |
| `capture_open_desktop()` | polls the largest canvas or video in `#canvas-container`: cancels a client dialog over it (never OK), takes an element screenshot, has the page decode that PNG onto a 32 by 32 grid, and saves the same PNG once at least 8 cells have `max(R, G, B) >= 24` and either the grid's luminance range or a cell's chroma reaches 24, with no dialog in the frame, bounded by `desktop_paint_ms` (60 s); a blank, uniformly gray, or dialog-covered timeout, a page closed or outside the screenshot allowlist, or a screenshot or decode error returns `None` (see "The check-in capture") | none: a missing photo never fails the step |
| `disconnect()` | closes the browser context: the Blast connection goes with it, the Windows session keeps running | `UNEXPECTED` |
| `log_off(name)` | Opens a desktop with an existing session. It can accept one exact initial Fullscreen permission, guards every input, signs out through Windows Run and checks the named tile on a fresh list. See “Confirming a log off” below. Returns the list screenshot or `None`. | `ALREADY_LOGGED_OFF`, `DESKTOP_DID_NOT_OPEN`, `LOGOFF_NOT_CONFIRMED`, `DESKTOP_NOT_FOUND`, or the reasons of `login()` during recovery |
| `client_bundles()` | GETs `<portal>/index.html` through Playwright's request API, opens no page and does not log in, returns the file names of its `<script src="*.js">` bundles | `PORTAL_UNREACHABLE` (no answer or a status other than 200), `UNEXPECTED` (no bundle named) |
| `browser_version()` | starts headless Chrome at `chrome_path` as a browser of its own, reads its version, closes it; opens no context and no page | `UNEXPECTED` |

`client_bundles()` and `browser_version()` take no screenshot. A browser of its own
for `browser_version()` lets the deploy smoke find a Chrome that Playwright can no
longer drive without touching the portal or the run's browser.

A run starts the browser inside the first `login()`, in the step whose failure reason
is `PORTAL_UNREACHABLE`. A Chrome that does not start therefore fails a run as
`PORTAL_UNREACHABLE`; only the probe, through `browser_version()`, tells the two apart.

Each context presents an ordinary Chrome user agent whose major version is the started
browser's. Every step has a timeout from `HorizonTimeouts`; the defaults are for the
live portal.

### Selectors

Every selector was read from the compiled Angular templates of the HTML Access 2312.1
bundle (`app-htmlaccess.4eb7424a56fc03317f06.js`, client 8.12.1): first for RFC HT-001,
and again for HT-002 after the first live run found the tile, the canvas and the
log-off item wrong.

| Constant | Value | What the bundle renders there |
|----------|-------|-------------------------------|
| `USERNAME_FIELD`, `PASSWORD_FIELD`, `LOGIN_BUTTON` | `#username`, `#password`, `#loginButton` | the login form on `#/home` |
| `DIALOG_OK`, `DIALOG_CANCEL`, `_MODAL` | `#okDialogBtn`, `#cancelDialogBtn`, `.modal-content` | Checkout verifies the visible dialog title, body and both controls together before a single initial grant. The message ID is optional. Morning and later dialogs remain Cancel-only. |
| `ANY_TILE` | `li:has(> button[id^='launch-'])` | a desktop tile `li#<id>`, which carries no `title` |
| tile by name | `li:has(> button[id^='launch-'][title="<name>"])` | the tile whose launch button `button#launch-<id>` carries the desktop's name; the name is written as a CSS string, so quotes, backslashes and non-ASCII letters match |
| `LAUNCH_BUTTON` | `button[id^='launch-']` | the launch button; it also holds the tile's icons, the "…" button and, while open, the menu |
| `TILE_MENU_BUTTON` | `button.overflow-button[aria-haspopup]` | the tile's "…" button (`overflow-button app-item-action`), which stops its click, so opening the menu never launches the desktop |
| `TILE_MENU` | `.content-menu .context-menu-container` | `share-contextmenu.content-menu > ul#context-menu-container`, rendered inside the tile only while the menu is open |
| `LOGOFF_MENU_ITEM` | `#menu-item-logoff-btn` | an `li` the client hides with `[hidden]="!showLogOffDesktop"`; it is never disabled |
| `DESKTOP_CANVAS` | `#canvas-container canvas` | the canvas the Blast session appends to `#canvas-container` (WMKS `canvas#mainCanvas` in a `div#wmksContainer<N>` kept hidden until it connects; `canvas#primary-monitor` on the multi-monitor path). The service `canvas#canvas` beside the container is never shown |
| `BLAST_PATH_PREFIXES` | `/r/`, `/d/` | the WebSocket paths read for the Blast connection; logged, never decisive |

The overflow button toggles the menu. A read interrupted during dismissal can leave the
menu visible. Before an ordinary status read opens the named tile's menu, the adapter
checks for an earlier menu still visible on that tile. It clicks the page body and
waits for that menu to hide before opening a new one. The menu ignores Escape. No
menu item is clicked during dismissal.

### Two readings that are hypotheses

Two readings were inferred from the bundle and not measured on a logged-in portal; the
code marks each as a hypothesis in the one method that holds it:

- `_desktop_is_open()`: a canvas inside `#canvas-container` has a non-zero size. A
  WebSocket on a Blast path (`/r/…` or `/d/…`) is looked for and logged with the
  "desktop open" line, but it does not decide the verdict: the paths cannot be checked
  without a login. If the client renders the desktop into a `<video>` (H.264), the
  canvas may stay empty; the first live run says whether that happens. The success
  photograph is a different reading: it judges an element screenshot of the largest
  canvas or video inside `#canvas-container`, while this signal still reads the canvas
  size only;
- `_tile_session_state()`: the tile's menu offers `#menu-item-logoff-btn` (no `hidden`
  attribute) only when Windows holds a session. The bundle derives it from the
  broker's `canLogoff` and a non-empty session `state`. The attribute is read rather
  than the item's visibility, which the client's stylesheet, not in the bundle, could
  override. The tile cannot tell whether another client is attached, so a session
  reads as `DISCONNECTED`, and `CONNECTED` is only ever this client's own open
  desktop. The tile shows the list the page last fetched, as the client has changed
  it since; "Confirming a log off" below is why that matters.

The probe never logs in, so it cannot confirm either reading. The first measurement is
the manual `checkin --force` and `checkout --force` on the VPS (`docs/guides/deployment.md`).

### Confirming a log off

`log_off()` first reads the named tile's session state and answers `ALREADY_LOGGED_OFF`
when Windows already has no session. Otherwise it opens the desktop over Blast. Before
every mouse or keyboard action it polls the same composited-frame rule as the check-in
capture: the largest remote surface must be painted and no client dialog may be over it.
This wait is bounded by `desktop_paint_ms` and saves no artifact. A desktop that never
becomes ready receives no further Windows input and fails as `LOGOFF_NOT_CONFIRMED`.

Each checkout attempt can grant Fullscreen once before Windows input on `#/desktop`. A single
visible `.modal-content` must contain separate visible elements for the title
`Fullscreen` and the sentence `Click OK to grant permission for full screen.`
The final period is optional. The adapter checks each button label separately.
It removes only the trailing OK and Cancel labels from the normalized visible
text, then requires the entire remainder to match the title and sentence. This
works whether CSS or a text node provides the space between the buttons.
Recognition works without `#dialogMessage` and without a specific heading class.

The adapter checks the page for exactly one visible `#okDialogBtn` and one visible
`#cancelDialogBtn`. Both must belong to that modal, bear the expected labels, be
enabled and have unobstructed centres. The labels must read `OK` and `Cancel`.
The check and activation of that same OK element run in one synchronous browser task.
Only a boolean leaves the browser.
A replacement dialog cannot inherit an earlier decision to grant permission.

If the desktop opens before the offer, the adapter waits up to `action_ms` for
a visible modal or either control. Absence, disappearance and rejection consume
the initial opportunity. A visible unknown dialog gets Cancel only. An unresolved
modal blocks input even if both buttons vanish. After a grant, the adapter waits
within the same deadline for no visible modal or dialog button to remain. Hidden
copies may stay mounted. A decorative SVG without text contributes no label.
The adapter then checks the painted surface and restores focus. Morning and all
later offers remain Cancel-only. The initial offer logs distinguish grant, refusal
and absence without recording screen text.

Painted requires at least eight lit cells and either a luminance range of at least 24
across the sampled cells or chroma of at least 24 within one cell. A uniform bright-gray
repaint has neither form of variation, so it is not ready. A solid-colour desktop can pass
through chroma, while ordinary grayscale window content can pass through luminance
variation.

Each readiness/refocus boundary focuses the surface between two painted/dialog-free
passes, then focuses it again. WMKS binds input handlers to its own element, and focusing
can make the Fullscreen offer reappear. Cancel moves focus to the dialog button, so the
final focus returns the next action to Windows. A final Cancel-only dialog check follows
that focus; if focusing raised another offer, the boundary cancels it and fails closed
before the next key. The adapter uses `focus()` rather than a click whose actionability
could be blocked by a dialog between mouse-down and mouse-up.

Before opening Run, the adapter looks for an existing one in a composited remote frame.
The frame is rescaled to 1280×720 and judged in the geometry measured from the v1.1.6
production frame. Ranges below are half-open, in remote pixels:

| Reading | Horizontal and vertical ranges | Sampling and required ratio |
|---------|--------------------------------|-----------------------------|
| Light title | `x=[24,440)`, `y=[424,452)` | every fourth pixel on both axes; at least 75% light |
| Light body | `x=[24,440)`, `y=[456,514)` | every fourth pixel on both axes; at least 65% light |
| White input | `x=[116,430)`, `y=[522,540)` | every second pixel on both axes; at least 85% white |
| Contrasting top and bottom borders | `x=[112,434)`, `y=[520,522)` and `y=[542,544)` | every pixel on both axes; each band at least 40% contrasting |

Light means `min(R,G,B) >= 200` with chroma at most 35. White means
`min(R,G,B) >= 225`. A contrasting border is either dark (`max(R,G,B) <= 170`) or
chromatic (chroma at least 80), which admits the focused field's blue border. Both border
bands are sampled on every row; sampling every second row skipped both live lines. The
reading uses no localized title, OCR or HTML Access selector. HTML Access dialog guards
run immediately before and after the frame, so Fullscreen cannot be interpreted as Windows
Run. A positive reading skips Win+X and the Start/Run mouse clicks. The readiness/refocus
pass restores the remote surface's focus, and typing proceeds directly in the existing Run
dialog. An absent or uncertain reading falls back to the scaled Win+X path.

The Windows path is the one proven by the live diagnostic. On the owner's 1280×720 remote
desktop it right-clicks Start at `(20,700)` and left-clicks Run at `(85,600)`. Each point
is scaled into the largest surface's current CSS bounding box; missing or empty bounds
stop the sequence before Windows input. These are explicit coordinates for that desktop,
not a claim about every Windows layout.

Windows gives the browser no readiness signal for Run's edit field. The adapter waits
2 s, cancels a late offer and restores focus to the painted surface before Ctrl+A.
It checks that Ctrl+A targeted the original surface before typing `shutdown /l`
with 50 ms between keys.

For this command only, a temporary browser guard checks keyboard events before they
reach the focused element. It requires the desktop route, the same visible, connected
and focused surface, and no visible client dialog. Loss of focus during selection or
typing, an unexpected key or an incomplete sequence invalidates the command. The guard
blocks further key events and withholds Enter. The adapter logs `Horizon checkout
input interrupted` and fails the attempt as `LOGOFF_NOT_CONFIRMED`. Restoring focus
cannot repair a partial command.

Only after a complete replacement does the adapter recheck readiness and capture the
checkout evidence. An offer during the screenshot can be cancelled. The original
surface must regain focus before Enter. The guard checks again when the browser
dispatches Enter, so an intervening dialog cannot receive that key. A missing
screenshot does not change the verdict.

The guard compares each event to the fixed expected input in the page and retains
only progress flags, a stage and a count. It sends boolean checks to the adapter
without exporting key values. The adapter removes the temporary listeners on exit
through an `AbortController`. A closed or replaced document discards its listeners.
Browser delivery cannot establish what Windows processed. The broker must still
confirm the sign-out.

The adapter does not send Meta+R or the broker's tile-menu `kill-session` command. The old
`_confirm_logoff_dialog()` and `_answers_kill_session()` path is gone.

**Live evidence from v1.1.1.** On 2026-11-23, after a successful check-in, the released
v1.1.1 `checkout --force` made three attempts at 22:18 MSK. Each opened the desktop and
then failed after about 31 s with `logoff_not_confirmed` and `TimeoutError`. The retries
disconnected, and no attempt reached `NO_SESSION`. The adapter had left keyboard focus on
the tile launch button. Public WebMKS source binds keyboard handlers to the widget
element, which established the missing focus as the cause. Released v1.1.1 does not
contain the surface-click correction above. That correction shipped in v1.1.2, whose
live result follows.

**Live evidence from v1.1.2.** On 2026-11-24 at 00:50 MSK, the released v1.1.2
`checkout --force` again made three attempts. Each opened the desktop and then failed
after about 31 s with `logoff_not_confirmed`. The run failed without reaching
`NO_SESSION`. Surface focus alone was therefore insufficient. This release still typed
the whole command immediately after Meta+R. A fixture Run dialog that rejects input for
its first 250 ms reproduced the live-shaped failure, showing that immediate typing can be
lost even with correct focus. Released v1.1.2 does not contain the 2 s wait and 50 ms key
pacing above. That pacing correction shipped in v1.1.3, whose live result follows.

The v1.1.2 run wrote no new failure screenshots. At that release, a missing or closed
page and a route outside the screenshot allowlist each returned `None` silently, so the
logs cannot say which skip occurred. The safe skip diagnostics below now distinguish
those cases.

**Live and staged evidence from v1.1.3.** On 2026-11-24 at 03:07 MSK, the released
v1.1.3 `checkout --force` completed three attempts with `logoff_not_confirmed`, despite
surface focus, the 2 s Run wait, and 50 ms key pacing. A later staged diagnostic captured
a gray frame after focus, a desktop without Run after Meta+R, an unchanged desktop with
no visible command after typing, and the HTML Access Fullscreen dialog after Enter. No
HTML Access dialog was present before focus, Meta+R, or typing. The focus, Cancel, and
refocus sequence above guards that dialog path without accepting OK.

A second staged run captured uniform light-gray frames both before and after Meta+R. The
real blue desktop appeared only afterward, still with no Run dialog. The old readiness
predicate accepted any eight bright cells, so the uniform gray repaint was falsely judged
ready and Meta+R went out before the real desktop. The luminance-or-chroma variation rule
above is the correction. Before the later Win+X diagnostic, it had passed local fixture
verification but had not been retested against the live portal. Those staged diagnostics
were evidence of the failure, not a live-success record.

**Live Win+X proof on 2026-11-24.** The uncommitted staged diagnostic replaced Meta+R
with a scaled Start right-click and Run left-click. It used Ctrl+A to replace the partial
command already in Run, typed `shutdown /l`, captured the field before Enter, and pressed
Enter once. The Windows session ended, and a subsequent production check-out returned
`already_logged_off` with exit 0. This proves the diagnostic sequence, not the new
production implementation. The production path above ports that sequence. Its v1.1.5
live result follows. The diagnostic stays outside the tracked source and no sandbox run
logs in to the live portal.

**Production state evidence from v1.1.5.** On 2026-11-25, production check-in succeeded,
but all three checkout attempts stopped at `Horizon desktop not ready for Windows input`.
Each failure screenshot showed an empty Windows Run dialog left open by the staged
diagnostics, and no typing occurred. The existing-Run state path above addresses that
state without weakening the HTML Access dialog guards. It has passed local fixture and
acceptance verification, but the new reuse implementation itself has not been retested
against the live portal.

**Production failure evidence from v1.1.6.** On 2026-11-25, attempts 1 and 2 again
reported `Horizon desktop not ready for Windows input` although their screenshots showed
a painted desktop and the empty Run dialog. The old detector used the earlier fixture's
geometry and a dark-border assumption. Its every-second-row sampling also skipped the
live focused field's one-pixel blue horizontal borders. Attempt 3 showed the fully typed
command before one Enter, then failed with `TimeoutError`. Its final fresh launch-items
screenshot said `No Running items` behind a Fullscreen dialog. The broker read had tried
to open the tile menu without cancelling that modal. The corrected candidate measures
the live Run geometry, accepts its contrasting border and cancels a fresh-list dialog
before reading the tile. Offline browser checks recognise all three desktop evidence
frames and reject the launch-list frame.

**Merged candidate evidence from 5a81342.** The exact merged source ran from the VPS
candidate directory after a successful production check-in. Attempt 1 visibly typed
`shutdown /l` and pressed Enter, then timed out. Its final fresh-list screenshot showed
`No Running items` behind Fullscreen, but no fresh-list Cancel was logged: this offer
appeared after the immediate pre-menu check. Attempt 2 skipped as `already_logged_off`,
which proves Windows ended but is not first-attempt `NO_SESSION` confirmation. The subsequent
100 ms wait and recheck did not establish a synchronization boundary.

**Merged candidate evidence from 6b041fd.** Import-path inspection confirmed that the VPS ran
this exact merged source. The first attempt cancelled the initial Fullscreen offer, visibly
typed `shutdown /l` and pressed Enter, then timed out on the fresh list. The second attempt
skipped as `already_logged_off`. Fullscreen appeared later than 100 ms and intercepted the
actual overflow click. The recovery below therefore starts from that click's timeout rather
than from another observation delay.

**Merged candidate evidence from cd694c65.** Import-path inspection confirmed the exact merged
source. Attempt 1 showed Fullscreen over Run after the final guards, with `shutdown /l`
selected, and then failed immediately as `logoff_not_confirmed`. Attempt 2 ended Windows but
fresh-list confirmation timed out; attempt 3 skipped as `already_logged_off`. Cancel-only
recovery therefore remained asynchronous even with actual-click interception. The earlier
staged diagnostic had already proved that the same `#okDialogBtn` click and full-hide barrier
succeed for this exact permission; its Meta+R failure was unrelated. The checkout-only grant
above removes the recurring initial offer at its source without changing morning Cancel
behavior or the fresh-list recovery.

**Staged evidence from d158cf1.** Login and check-in succeeded. All three checkout
attempts opened the desktop and timed out without a `Horizon sign-out` phase record.
The final view still showed Fullscreen, the sentence ending in a period and both
buttons. The check-in photo arrived on the first send. The checkout photo arrived
after one connection retry.

This evidence leaves the live element IDs, the exact operation that stalled and
delivery of Enter to Windows unknown. The local fixture reproduced a timeout with
a missing message ID and exposed grants with an incorrect or absent title. The
revised checks have only been exercised offline. A
[new staged check](../../../../guides/deployment.md) requires separate approval.

#### Confirming the broker result

As soon as the single Enter returns, `log_off` starts the monotonic
`logoff_confirm_ms` budget (60 seconds by default). While the desktop route
remains open, it checks whether the guard allowed Enter. An explicit refusal
ends the attempt, even if the page then closes. A Playwright error on the same
live desktop also ends the attempt.

If the page has already closed or left `#/desktop` when Enter returns, the adapter
proceeds directly to read-only broker verification. If the guard check itself raises
a Playwright error, the adapter checks the page again. Only a closed page or a route
change permits it to continue and log `Horizon desktop left during Enter check`.
The time spent checking the guard counts against the original deadline. The same
single login allowance applies. The adapter sends no further Windows input in this
attempt.

Each poll reads a fresh list from a reload of
`#/launchitems` or a recovery login. A route change alone can display the client's
cached list. The adapter waits for the desktop route to change before reloading,
because reloading `#/desktop` could start another Blast connection.

Until the adapter has used its one recovery login, the route, reload and list waits
together get at most one third of the original budget per poll, capped by the time
left. Keeping that allowance stable prevents a normal reload from triggering a new
login just because earlier reads kept finding an active session. The initial wait
reserves time for recovery if the desktop route stalls, the list never renders,
the page closes or the web session expires. The adapter starts
a fresh context, authenticates and waits for a tile. The old login form
can still be visible while the browser renders the new route. It cannot establish
a second expiry during that transition. A failed recovery list check takes no
screenshot, even if the hash already says `#/launchitems`. Recovery sends no
Windows input.

An explicit refusal remains `LOGIN_REJECTED`. A visible session leads to another
poll while time remains.

If the page closes or returns to `#/home` during the menu read, the immediate status
read or the pause between polls, the adapter discards that read, even if the old
menu still returned a hidden item. With time and the one recovery login still available,
it authenticates and reads the new list. A missing
item or an unrelated obstruction on a live list cannot trigger that recovery. A second
loss or an expired deadline leaves sign-out unconfirmed.

The adapter finds the tile by its launch button's title. It cancels a visible client
dialog and waits for both buttons to hide. If a later dialog intercepts the overflow
click, the adapter limits that click to 1,000 ms, cancels the dialog and repeats only
the menu opening. On a live list a timeout without a visible dialog propagates immediately.
A dialog with only OK must disappear on its own. The adapter never accepts it.

Only a present `#menu-item-logoff-btn` with the `hidden` attribute in the named
desktop's menu establishes `NO_SESSION`. A different tile, missing item, closed
connection or `No Running items` text cannot confirm sign-out. An absent target in
a populated list raises `DESKTOP_NOT_FOUND`. An unreadable item, an obstruction
or an active session at the deadline raises `LOGOFF_NOT_CONFIRMED`.

The optional success screenshot gets at most one third of the time left after
confirmation so a screenshot timeout leaves time for the required status check.
The immediate `desktop_status(name)` reads that last list again with the same
Cancel-only protection, deadline and login allowance. It reopens the menu to check
the item. If the session is active again, this read returns `DISCONNECTED` immediately
and the application fails the attempt. A subsequent application attempt starts with
an ordinary login. The adapter leaves the application's retry and skip policy unchanged.

The adapter caps navigation, form actions, polling, menu opening, attribute reads and
menu dismissal by the time left. It checks the deadline again before accepting evidence.
Browser context creation and teardown have no per-call timeout. A failure screenshot
is best-effort after the verdict. This deadline bounds confirmation and cannot force
the browser process to return on an exact wall-clock tick.

Diagnostic entries contain `phase`, `elapsed_ms` since Enter and `outcome`. Look for
`route`, `reload`, `list` or `login` failures before the menu read. A `logoff_item`
failure describes the control read. The `poll` phase covers the wait between reads.
A `session_lost` outcome identifies the phase that led to recovery. The `broker` and
`status` entries each report `active` or `confirmed`. The adapter logs
`Horizon desktop logged off` before taking the optional screenshot and rechecking
status. Use the [run result](../../../application/features/evening-checkout/SPEC.md)
to judge the attempt. Phase records omit the desktop name, URLs, credentials and raw
exception text.
The historical timeouts did not identify the failing operation. Only a controlled
VPS run and the owner's attendance record can establish the live result.

### Success screenshots

`open_desktop()` returns `None` and does not take the success photograph.
`capture_open_desktop()` and `log_off()` answer with the path of a screenshot the use
case can put into the run report. A screenshot never changes a step's verdict.
`success_settle_ms` is gone.

- `capture_open_desktop()`: the first painted frame of the remote surface with no
  client dialog in it, written through `screenshot_path(RunKind.CHECKIN)`, or `None`.
  "The check-in capture" below is the whole rule.
- `log_off()`: after the Run field is replaced and readiness is restored, the desktop is
  photographed as `RunKind.CHECKOUT` before Enter. After the fresh launch-items list has
  confirmed the session gone, that list is photographed through the same shared page
  screenshot. There is no settle; the returned path is the confirmed list, not the field.

The shared page screenshot is what failures and `log_off` use. Its allowlist is the
same pair of routes, read when the shot is taken, so a page on `#/home` is not
photographed and the answer is `None`. A missing page logs
`Horizon screenshot skipped: no page`. A closed page logs
`Horizon screenshot skipped: page closed`. A route outside the allowlist logs
`Horizon screenshot skipped: route outside allowlist`. After checking the route,
the adapter also checks for the username and password controls. Either control on
the page produces `Horizon screenshot skipped: login controls present`. If the
adapter cannot inspect the page, it takes no screenshot. These diagnostics contain
no URL or page content. A Playwright error or a disk error (an `OSError`, for instance from
writing the file) while taking that screenshot is logged as
`Horizon screenshot failed: <Type>` and answers `None`. The step still succeeds. A
failure screenshot is named by the `run_kind` the client was built with. Because the
shared method catches disk errors too, a failure whose screenshot the disk refuses
raises a `HorizonClientError` without a screenshot rather than an `OSError`.
`capture_open_desktop` catches the same disk error and returns `None` instead of
failing the step.

### The check-in capture

`capture_open_desktop()` takes samples until one is saved or its bound runs out. One
sample does this, in order:

1. The page must be live and on `#/launchitems` or `#/desktop`. A page that is gone,
   closed or on any other route stops the capture before anything is read or
   photographed: it returns `None`, writes nothing and logs no "still blank" line.
2. A client dialog over the desktop is read by its visible buttons
   (`#cancelDialogBtn:visible`, `#okDialogBtn:visible`). A visible Cancel is clicked,
   with a timeout of what is left of the bound, and logged as `Horizon client dialog
   cancelled before desktop capture or input`. OK is never clicked, because on the
   Fullscreen offer it
   grants full screen, so a dialog that shows only OK is waited out. Either way this
   sample takes no frame and the next poll looks again, so a dialog that closes slowly
   or comes straight back is not photographed. `open_desktop` cancels the first
   Fullscreen offer. The client can show it again after that, as in the check-in photo
   of 2026-10-24, and this step is what keeps it out of the frame.
3. The surface is the largest canvas or video inside `#canvas-container`
   (`#canvas-container canvas, #canvas-container video`) by the area of its bounding
   box, so a smaller bright canvas does not paint a black desktop. A missing surface,
   or one that holds no bitmap yet (a canvas of width 0, a video with no frame), waits.
4. An element screenshot of that surface is taken as a PNG, with a timeout of what is
   left of the bound.
5. The page judges that PNG. The bytes arrive as base64 and become a `Blob` and an
   `ImageBitmap` (`createImageBitmap`), drawn onto a 32 by 32 canvas (`_SAMPLE_SIDE`)
   with smoothing off, so each cell is one pixel of the frame. The page answers the
   number of cells with `max(R, G, B) >= 24` (`_LIT_CHANNEL`), the luminance range
   across cells, and the largest chroma within a cell. Python requires at least 8 lit
   cells (`_LIT_CELLS_REQUIRED`) and either luminance range or chroma of at least 24
   (`_FRAME_VARIATION_REQUIRED`). A uniform gray frame therefore cannot pass, while a
   solid-colour desktop passes through chroma and normal grayscale windows pass through
   luminance variation.
6. A painted frame is checked for a client dialog once more, as in step 2. A dialog
   that came in after the first look is in this frame, so the frame is discarded and
   the next poll looks again.
7. Otherwise the same PNG bytes are written to `screenshot_path(RunKind.CHECKIN)`. The
   pixels judged are the pixels saved, and no second screenshot is taken.

Between samples the capture waits `poll_ms`, or what is left of the bound when that is
shorter. A page that has closed is not waited on, and the next sample stops at step 1.

**The composited frame, not the surface.** The verdict judges the element screenshot,
the composited pixels Telegram receives, and never reads the live surface's bitmap.
HT-009's RFC decided this ("not a WebGL readback"). HT-010 briefly read the surface with
`drawImage` instead, and its review measured a 1920 by 1080 WebGL canvas without
`preserveDrawingBuffer` reading 0 of 1024 lit cells that way while its element
screenshot read 1024 (Google Chrome 155 and Playwright Chromium 156, headless). HT-010
therefore restored the decision. Nothing in the repository records whether the 2312.1
client draws `#mainCanvas` through 2D, WebGL or a `<video>`. The decode loads no URL, so
the portal's content security policy cannot block it, and a `Blob` never taints the
canvas. The adapter carries no PNG codec.

**The bound.** `HorizonTimeouts.desktop_paint_ms` (60 s by default) bounds the whole
capture. A sample starts only while at least `_SAMPLE_FLOOR_MS` (250 ms) of the bound
are left. The Cancel click, the screenshot and the pause each wait at most what is left,
and at least 1 ms, because Playwright reads 0 as no timeout. The in-page decode takes no
timeout, since Playwright's `evaluate` has none, so the bound holds to within one
in-page decode: about 0.5 s in the worst case measured. A sample needs about one
screenshot plus one decode. HT-010's fix and its review measured a 1920 by 1080 noise
frame (5.9 MiB, the worst-case PNG) at 261–409 ms for the screenshot and 468–562 ms for
the decode, and a solid 1920 by 1080 desktop at 46–90 ms plus 4–9 ms (Chrome 155 and
Chromium 156, headless, on a Mac). `_SAMPLE_FLOOR_MS` is therefore a floor, not a
guarantee: a sample started with 250–850 ms left can still run out on a worst-case
frame, and it then logs `Horizon screenshot failed: TimeoutError` and returns `None`.

**What it answers.** When the bound runs out, the capture logs what its last sample saw
and returns `None`: `Horizon desktop still blank` after a blank or missing surface,
`Horizon client dialog still open` after a dialog. A bound shorter than the floor starts
no sample and logs `Horizon desktop still blank`. A `PlaywrightError` (a screenshot that
fails or times out, a frame the page cannot decode, a page that closes inside a sample),
an `OSError` (the disk) or a `ValueError` (the page answered something other than a
surface reading or a count) is logged as `Horizon screenshot failed: <Type>` and returns
`None`. No file is written in any of these cases, and none of them raises out of the
capture.

### Secrets and failures

The password is typed into `#password` and goes nowhere else. A screenshot, of a
failure or of a success, is taken only on an allowlist of routes after the login page
(`#/launchitems`, `#/desktop`); a page on any other route is never photographed.
Playwright tracing is never started. A Playwright error inside a step is re-raised as `HorizonClientError`
without its cause (`from None`) and logged by its type only, so no message text the
library composed can carry a value.

`close()` is best-effort. By the time it runs, the run has reported, so a context or a
browser that fails to close is logged as `Horizon <part> did not close: <Type>` and not
raised; the Playwright driver is stopped whatever happened before. A run that
succeeded therefore does not exit 1 on the way out.

## Invariants

- The login page is never photographed. Page screenshots and the capture sample both
  refuse a route outside `#/launchitems` and `#/desktop`.
- The capture never answers a client dialog with OK. It clicks Cancel or waits, and it
  saves no frame a dialog showed in.
- The check-in photo is the frame that was judged: the composited element screenshot,
  never a readback of the surface's bitmap.
- A uniform gray or blank frame is not painted, even when every cell is bright. Real
  content is distinguished by luminance variation across cells or chroma within a cell.
- `desktop_paint_ms` bounds the capture and the sign-out input-readiness wait to within
  one in-page decode.
- Every sign-out action boundary requires painted and dialog-free readiness and restores
  surface focus. Before any Windows input, checkout grants only the exact known initial
  Fullscreen permission once and waits for the modal and both buttons to hide. A different
  or later dialog is never accepted. Morning remains Cancel-only. A Cancel-only check
  follows the final focus. An existing Windows Run is recognised only by its remote
  frame/input geometry between HTML Access dialog guards and is never reopened. An absent or
  uncertain reading uses Start `(20,700)` and Run `(85,600)`, scaled into the current surface
  bounds; missing or empty bounds stop the sequence.
- Once Run is available, `log_off` waits 2 s and restores readiness/focus before pressing
  Ctrl+A and typing `shutdown /l` with 50 ms between keys. It captures checkout evidence,
  restores readiness and focus after the screenshot and permits at most one Enter.
  An interrupted replacement gets no Enter. It never sends Meta+R.
- Each confirmation shares one clock and at most one fresh login across all reads.
  A broker result received after the deadline cannot establish sign-out.
- A missing photograph never changes a step's verdict. `open_desktop` returns `None`
  and takes no success photograph. `capture_open_desktop` and `log_off` answer `None`
  when the photograph cannot be taken.
- No Playwright error message reaches a log or a `HorizonClientError`.
- `client_bundles()` and `browser_version()` never log in and never open a page.
- `disconnect()` never logs off.
- `close()` never raises a `PlaywrightError` and is safe to call more than once.
- One instance per process at a time: the sync Playwright driver refuses a second one
  in the same thread, so a client is closed before the next starts.

## API

Module `src/horizon_tracker/infrastructure/horizon_playwright.py`:

- `PlaywrightHorizonClient(*, horizon_url: str, username: str, password: str,
  chrome_path: Path | None, artifacts: ArtifactStore, run_kind: RunKind, timeouts:
  HorizonTimeouts | None = None)` — implements `HorizonClient`; a context manager whose
  exit calls `close()`. `chrome_path=None` uses Playwright's own Chromium. `repr` shows
  the portal URL and the run kind only.
- `HorizonTimeouts(page_load_ms=30_000, action_ms=15_000, login_ms=30_000,
  desktop_open_ms=90_000, logoff_confirm_ms=60_000, poll_ms=1_000,
  desktop_paint_ms=60_000)` — frozen. `success_settle_ms` and
  `kill_session_answer_ms` are not fields.
- `open_desktop(name) -> None` — returns once the desktop is open. It takes no
  success photograph.
- `capture_open_desktop() -> Path | None` — the saved PNG of the first painted frame
  of the remote surface with no client dialog in it, or `None`.
- `log_off(name) -> Path | None` — the path of the success screenshot of the launch
  list, `None` when none could be taken.
- Route and selector constants: `LOGIN_ROUTE`, `LAUNCH_ITEMS_ROUTE`, `DESKTOP_ROUTE`,
  `USERNAME_FIELD`, `PASSWORD_FIELD`, `LOGIN_BUTTON`, `DIALOG_OK`, `DIALOG_CANCEL`,
  `ANY_TILE`, `LAUNCH_BUTTON`, `TILE_MENU_BUTTON`, `TILE_MENU`, `LOGOFF_MENU_ITEM`,
  `DESKTOP_CANVAS`, `BLAST_PATH_PREFIXES`.

## Testing

Tests: `tests/integration/infrastructure/test_horizon_playwright.py`,
`tests/acceptance/steps/test_client_dialog_in_the_photo.py`. The adapter tests drive a
real Chromium against a local copy of the HTML Access markup
(`tests/fixtures/htmlaccess/`) served on localhost by `tests/support/htmlaccess_portal.py`,
never the portal; CI installs the browser with `playwright install --with-deps
chromium`. The paint rule is tested through `capture_open_desktop` and through the input-readiness
wait in `log_off`. The fixture reproduces the bundle's structure where the adapter reads
the page: the tile, the tile menu with its `[hidden]` items, its document-click dismissal
and its "…" that toggles, and the canvas the Blast session appends. Its Windows keyboard
and mouse handlers are bound to the WMKS container rather than the document, matching the
real client's focus requirement. Mouse coordinates are converted from the canvas CSS box
into the 1280×720 remote space, so the sign-out regression proves coordinate scaling. It
requires Start right-click, Run left-click, Ctrl+A, the typed command and Enter in order,
with no Meta key and no broker `kill-session` request. Only the exact `shutdown /l`
command ends the fixture Windows session. With `run_already_open`, the fixture instead
draws Run at the measured v1.1.6 geometry, with a light frame, white input and one-pixel
focused blue borders, and starts with its field active. The regression requires zero mouse
clicks and the existing-Run input event; the plain-desktop regression retains the Win+X
event, so the two states cannot silently collapse into one path. With
`fullscreen_on_fresh_list`, the reloaded broker list carries a modal Fullscreen offer that
blocks the tile menu until Cancel. `fullscreen_on_fresh_list_delay_ms` instead queues that
offer asynchronously. The delayed acceptance scenarios use 50 ms and 250 ms offers. Their
step holds the real overflow click until the modal is visible and requires a genuine
Playwright timeout, so neither a fast menu open nor a synthetic exception can satisfy them.
The 250 ms scenario is the merged-6b041fd control and was RED with `logoff_not_confirmed`.
The integration regression proves that the first check is absent, records one real blocked
overflow click, and requires a fresh-list Cancel before the unchanged tile read. All require
no fresh-list OK and confirmed `NO_SESSION` after one Enter. Separate hooks raise Fullscreen as
the post-Run wait and pre-Enter screenshot return. Both regressions require Cancel, fresh painted
readiness and surface focus before Ctrl+A, typing and Enter, no later OK, exactly one Windows
Enter and fresh `NO_SESSION`. A final-focus regression raises the offer after the last
`focus()` and proves that its clean-dialog check blocks all further keys.

`initial_fullscreen_delay_ms=250` paints and opens the desktop before the initial offer. Its
integration and executable acceptance controls were RED on the old Cancel-only checkout: no
grant was recorded before Windows input. They now require exactly one OK after the real offer
and before real Start/Run mouse events, with both buttons hidden and the canvas focused at
keyboard input. A post-Run offer in the same scenario must still be cancelled without another
OK. A different initial dialog message is also cancelled without OK, and a delayed morning
capture remains Cancel-only. These controls await dialog visibility and add no input delay.

The fixture's Run dialog ignores command characters for its first 250 ms after either Run
path. The sign-out regression asserts one 2000 ms wait, a 50 ms `Keyboard.type` delay and
one checkout page screenshot before Enter, in addition to surface focus and event order.
Immediate typing therefore reproduces `logoff_not_confirmed` instead of passing. A
rejected-login test also asserts the `route outside allowlist` screenshot-skip diagnostic
and checks that the password is absent from the log.

The paint regressions reject a uniform `rgb(220, 220, 220)` frame without saving it and
accept a blue desktop carrying normal grayscale windows. A focus/refocus regression
changes the surface from that gray to `rgb(0, 120, 215)` and asserts that the Start
right-click is sent only on the blue frame. Other regressions make focus or the Start
click trigger the Fullscreen offer and require Cancel before Windows input, with no later OK
acceptance after the one initial checkout grant.

The repeated-read regression leaves the menu visible with a stale hidden Log Off
item over a list that still contains an active session. The next status read must
return `DISCONNECTED`, leave the menu closed and send no broker command.

The fixture's own assumptions, each stated in its header and chosen so the adapter cannot
lean on them: the list is fetched only when the page loads and after a login, never on a
hash navigation, and the menu closes a while after the document click. The fixture broker
can refuse a log off, end the session only a few lists later, or serve one list per login
so that a reload lands on the login form. The page can fall back to `#/home` a while after
the desktop drew. `capture_open_desktop` then saves nothing and does not log `Horizon
desktop still blank`. The fixture can paint the desktop when it draws (`paint_desktop`),
offer Fullscreen again a while later (`fullscreen_again_after_ms`), and let that offer
ignore Cancel (`fullscreen_sticks`). Its dialog is a modal over the remote surface, so a
frame taken while it shows carries it.

The tests also make the remote surface black, painted, painted later by a page timer, lit
in seven or eight cells or at a channel of 23, lit past its top-left corner only, a WebGL
canvas that keeps no drawing buffer (skipped when the browser offers no WebGL context), a
transparent bitmap over a painted CSS background, a smaller bright canvas placed before a
black desktop, or a larger video with no frame. They can fail the element screenshot, hand
the page a PNG it cannot decode, close the page after a blank sample, and give the capture
less than a sample needs. Every case the capture rule refuses returns `None` and writes no
file. The sign-out tests prove that a black desktop receives no Windows input and that a
desktop painted later receives it only after the paint.

The scripted checks in `tests/unit/infrastructure/test_horizon_playwright.py`
use a controlled clock and Playwright page doubles. They exercise timeout caps,
redaction, late evidence, repeated session loss, a stalled login, a slow route
transition, a screenshot timeout and loss of the page before the public status read.
The final guard checks cover page closure, a return to the list or login route,
a blocked Enter, a live-page error, a spent deadline and missing menu evidence.
The tests also close a page or return to the login route while reading either menu
and during the polling pause. They count desktop openings and Windows key presses,
bound the second login by the remaining time and exercise refusal and repeated loss.
A silent redirect during the status read leaves the old hidden item readable. The test
requires the active session on the new list to override that stale answer.
Privacy controls reject a recovery page whose tile never renders or whose login form
persists, and withhold screenshots if the credential check itself fails.
Browser integrations exercise a desktop route that never changes, an explicit
recovery refusal, a list containing only a different desktop and a late dialog.

The initial permission controls cover both accepted punctuation forms without
a message ID, an absent or hidden title, a wrong title, extra wording, duplicate
modals, a hidden decoy and a control outside the modal. Controls also exercise
CSS-only spacing, disabled or covered buttons and a visible modal that loses
both controls before input. Additional browser controls leave a hidden duplicate
mounted after dismissal and decorate approved and other offers with SVG. Input
tests interrupt selection, typing and Enter dispatch, or move focus to a different
target. They count subsequent key events without exporting their values.
The timing checks omit the offer, hide it or change its content immediately before
the browser task.
The fixture tests model these conditions without connecting to a live portal.

Ten acceptance scenarios drive this adapter on the fixture portal. Two run through the
check-in to the message the owner gets
(`tests/acceptance/features/client_dialog_in_the_photo.feature`):

- `A successful check-in's photo shows the desktop without a client dialog`
- `A client dialog that cannot be dismissed leaves the check-in a text success`

Six scenarios in `tests/acceptance/features/windows_sign_out.feature` drive the evening
adapter directly.

- `Windows Win+X sign-out is confirmed by a fresh broker list`
- `An already-open Windows Run dialog is reused without Win+X`
- `Fullscreen intercepting a fresh-list menu click is cancelled before retry`
- `Fullscreen arising in Run input gaps is cancelled before Windows input`
- `Checkout grants a delayed initial Fullscreen permission once before Windows input`
- `Checkout recognises the initial Fullscreen permission without a message ID`

Two more scenarios in the same feature run `EveningCheckout` with a single application
attempt. The fixture can stall a list until teardown or omit the target's logoff item.

- `A fresh login confirms Windows sign-out within the first check-out attempt after a list timeout`
- `An inconclusive broker read never confirms sign-out`

The check-in scenarios read the photo with `tests/support/photo.py`, which
decodes the PNG in a browser page. Every scenario in the other features runs on a fake
of the port (`tests/support/fakes.py`). A test on the fixture proves the fixture's
contract. The live portal is reached only on the VPS.

## Dependencies

Derived from the imports on reindex.

- Depends on: `ports`, `run-report`, `schedule`, `session-state`
- Used by: `cli`
- External contracts (declared in `.beadloom/_graph/landscape.yml`, not derived): consumes
  `http:horizon-client-bundle`, `http:horizon-broker-session` and `blast:desktop-session` from
  [`horizon-portal`](../../../external/horizon-portal/SPEC.md)

## Parent

`infrastructure` — [infrastructure README](../../README.md)
