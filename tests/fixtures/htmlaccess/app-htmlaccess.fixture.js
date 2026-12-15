// Fixture client: reproduces the hash routes of HTML Access 2312.1 (home -> launchitems ->
// desktop) and, where the adapter reads the page, the structure the real bundle
// app-htmlaccess.4eb7424a56fc03317f06.js renders. The fixture server plays the broker:
// /broker/xml where the real client talks to it on a log off, /fixture/* everywhere else.
//
// What is reproduced from the bundle, because the adapter depends on it:
//  - A desktop tile is li#<id> (no title) > button#launch-<id>[title=<name>], which holds
//    the icons, the overflow button.overflow-button.app-item-action[aria-haspopup] and,
//    while it is open, the tile menu; then div.ellipsis > p.ui-desktop-name[title]. The
//    overflow button stops its click, so opening the menu never launches the desktop.
//  - The tile menu is share-contextmenu.content-menu > ul#context-menu-container >
//    web-contextmenu > li#menu-item-*-btn. Each item is toggled by the hidden attribute,
//    never disabled: "Log Off" shows only for a desktop that holds a session. The menu
//    closes on a click anywhere in the document; Escape does nothing to it.
//  - The Blast session appends div#wmksContainer<N> (display:none until connected) with
//    canvas#mainCanvas into #canvas-container; canvas#canvas beside the container stays
//    hidden whatever happens.
//  - The client holds the launch-items list as its model and derives "Log Off" from the
//    item's logoffEnabled flag (canLogoff and a session state, set when the list arrives).
//    On OK of the log-off confirmation it clears that flag at once and only then sends
//    the kill-session request (launchItemsCtrlService._logoffDesktop): the tile shows
//    "no session" before the broker has answered, whatever the broker answers.
//  - The kill-session request is a POST of one XML document to /broker/xml:
//    <broker version='…'><kill-session><session-id>…</session-id></kill-session></broker>
//    (Kw.setRequestXML and Oi.createXML; the fixture puts the desktop id in session-id).
//  - With the broker's enableCredentialCleanupForHTMLAccess on, the client logs out of
//    the broker on beforeunload (_sendLogoutAction, LogoutFromBroker by fetch): a reload
//    ends the web session.
// What is the fixture's own:
//  - The list is fetched when the page loads and after a login, never on a hash
//    navigation, so the broker's state shows again only on a reload or a fresh login.
//    Whether the real client refetches on a hash navigation is not known; the adapter
//    must not depend on it.
//  - A click in the document closes the open menu MENU_CLOSE_MS later, not at once, so
//    an adapter that does not wait for the menu to go clicks "…" on a menu still open,
//    and the client's "…" toggles: that click closes the menu instead of opening it.
//  - The kill-session request leaves KILL_SESSION_HOP_MS after OK, standing in for the
//    client's path through its JSCDK command controller and router. A page reloaded
//    before then never sends it, so the adapter must let it leave before reloading.
//  - The broker acts on kill-session when it answers it, and a logout from the broker
//    before the answer cuts the request off: the session stays. Whether the live broker
//    drops a kill-session that way is not known; the adapter must not reload before the
//    answer, so that it does not matter.
//  - OK also sends set-last-user-activity to /broker/xml at once, answered at once: a
//    broker command beside the kill-session, so only the kill-session's answer is it.
//  - The broker can be told the log-off confirmation never shows (logoff_dialog).
//  - The page can be told to post a binary body (bytes 0xff 0xfe 0x00, not UTF-8) to
//    /fixture/telemetry on OK (binary_post): an unrelated request in the window the
//    adapter waits for the kill-session answer, standing in for telemetry or an upload.
//  - The page can be told to send kill-session at once on OK as a synchronous XHR
//    (kill_session_sync): the click handler returns only once the broker has answered,
//    so the answer is in before the adapter's click does. The real client sends it
//    asynchronously after its hop; this extreme only pins a wait armed before the click.
//  - The page can be told to fall back to #/home a while after the desktop drew
//    (drop_to_login_after_ms): a session lost right after it opened, so the adapter's
//    success screenshot, taken after a settle, meets the login page and must not take it.
//  - The page can be told to fill the remote surface with a colour once it draws
//    (paint_desktop): a painted Windows desktop, for a run that cannot paint it itself.
//    A second colour and delay (repaint_desktop, repaint_desktop_after_ms) model a desktop
//    that becomes painted only after the client has had time to show another dialog.
//  - The page can draw an already-open Windows Run dialog (run_already_open) into the
//    remote canvas at the v1.1.6 production geometry, with a focused blue input border.
//  - A freshly loaded launch-items list can carry one modal Fullscreen offer
//    (fullscreen_on_fresh_list), as the v1.1.6 post-Enter failure screenshot did.
//    fullscreen_on_fresh_list_delay_ms makes that offer appear only after the first
//    post-reload dialog check, matching the merged candidate's delayed live offer.
//  - The page can be told to offer Fullscreen again a while after the desktop drew
//    (fullscreen_again_after_ms), as the live client did on 2026-10-24 after the adapter
//    had cancelled the first offer, and to let that second offer ignore Cancel
//    (fullscreen_sticks): a dialog the adapter cannot dismiss. The dialog is a modal over
//    the remote surface (index.html), so a frame taken while it shows carries it.
(function () {
  "use strict";

  var app = document.getElementById("app");
  var routes = { "#/home": initHome, "#/launchitems": initLaunchItems, "#/desktop": initDesktop };
  var menu = { id: null, element: null };
  var launchItemsModel = null;
  var loggingOff = null;
  var credentialCleanup = false;
  var logoffDialog = true;
  var binaryPost = false;
  var killSessionSync = false;
  var fullscreenOnSurfaceClick = false;
  var fullscreenOnStartClick = false;
  var fullscreenOnFreshList = false;
  var fullscreenOnFreshListDelayMs = 0;
  var keepDesktopRoute = false;
  var initialFullscreenDelayMs = 0;
  var showInitialFullscreen = true;
  var initialDialogTitle = "Fullscreen";
  var omitMessageId = false;
  var initialDialogMessage = "Click OK to grant permission for full screen";
  var freshListFullscreenVisible = false;
  var wmksCount = 0;
  var windowsInputHandler = null;
  var windowsMouseHandler = null;
  var KILL_SESSION_HOP_MS = 40;
  var RUN_DIALOG_READY_MS = 250;
  var MENU_CLOSE_MS = 150;

  function byId(id) { return document.getElementById(id); }

  function element(tag, attributes, text) {
    var node = document.createElement(tag);
    Object.keys(attributes || {}).forEach(function (name) { node.setAttribute(name, attributes[name]); });
    if (text) { node.textContent = text; }
    return node;
  }

  function post(path, body, keepalive) {
    return fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
      keepalive: keepalive === true
    });
  }

  function record(name) { return post("/fixture/event", { name: name }, true); }

  function brokerDocument(message) {
    return "<?xml version='1.0' encoding='UTF-8'?><broker version='15.0'>" + message + "</broker>";
  }

  function broker(message, keepalive) {
    return fetch("/broker/xml", {
      method: "POST",
      headers: { "Content-Type": "text/xml" },
      body: brokerDocument(message),
      keepalive: keepalive === true
    });
  }

  function killSessionMessage(id) {
    return "<kill-session><session-id>" + id + "</session-id></kill-session>";
  }

  function killSession(id) {
    return broker(killSessionMessage(id));
  }

  // Blocks the click handler until the broker answers (kill_session_sync).
  function killSessionAtOnce(id) {
    var request = new XMLHttpRequest();
    request.open("POST", "/broker/xml", false);
    request.setRequestHeader("Content-Type", "text/xml");
    request.send(brokerDocument(killSessionMessage(id)));
  }

  function behaviour() {
    return fetch("/fixture/behaviour").then(function (response) { return response.json(); });
  }

  function render() {
    var route = location.hash.split("?")[0];
    if (!routes[route]) { location.hash = "#/home"; return; }
    closeMenu();
    fetch(route.slice(2) + ".html")
      .then(function (response) { return response.text(); })
      .then(function (html) { app.innerHTML = html; routes[route](); });
  }

  // --- #/home -------------------------------------------------------------------------

  function initHome() {
    byId("okDialogBtn").addEventListener("click", function () { byId("errorDialog").hidden = true; });
    byId("loginButton").addEventListener("click", function () {
      post("/fixture/login", { username: byId("username").value, password: byId("password").value })
        .then(function (response) {
          if (!response.ok) { byId("errorDialog").hidden = false; return; }
          launchItemsModel = null;
          location.hash = "#/launchitems";
        });
    });
  }

  // --- #/launchitems ------------------------------------------------------------------

  // The client's model of the list: fetched once per page load and after a login.
  function launchItems() {
    if (launchItemsModel !== null) { return Promise.resolve(launchItemsModel); }
    return fetch("/fixture/launch-items").then(function (response) {
      if (response.status === 401) { location.hash = "#/home"; throw new Error("not logged in"); }
      return response.json();
    }).then(function (items) {
      launchItemsModel = items.map(function (item) {
        return { id: item.id, name: item.name, omitLogoff: item.omitLogoff, logoffEnabled: item.session !== "none" };
      });
      return launchItemsModel;
    });
  }

  function launch(id) {
    sessionStorage.setItem("desktop", id);
    location.hash = "#/desktop";
  }

  function tile(item) {
    var li = element("li", { id: item.id, tabindex: "-1" });
    var launchButton = element("button", {
      id: "launch-" + item.id, title: item.name, tabindex: "0",
      "class": "ui-btn ui-btn-a ui-desktop-corner", "aria-label": "Launch"
    });
    var overflow = element("button", {
      "aria-haspopup": "true", "aria-expanded": "false",
      "class": "overflow-button app-item-action primary-text-color", "aria-label": "More options"
    });
    var nameBox = element("div", { "class": "ellipsis" });

    launchButton.appendChild(element("img", { "class": "ui-desktop-icon", alt: item.name + " icon" }));
    launchButton.appendChild(element("img", { "class": "ui-desktop-icon", alt: "desktop icon", hidden: "" }));
    launchButton.appendChild(overflow);
    launchButton.addEventListener("click", function () { launch(item.id); });
    overflow.addEventListener("click", function (event) {
      event.stopPropagation();
      event.preventDefault();
      if (freshListFullscreenVisible) { return; }
      toggleMenu(item, launchButton);
    });
    nameBox.appendChild(element("p", { "class": "ui-desktop-name", title: item.name }, item.name));
    li.appendChild(launchButton);
    li.appendChild(nameBox);
    return li;
  }

  function closeMenu() {
    if (menu.element !== null) { menu.element.remove(); }
    menu = { id: null, element: null };
  }

  function toggleMenu(item, host) {
    if (menu.id === item.id) { closeMenu(); return; }
    closeMenu();
    menu = { id: item.id, element: contextMenu(item) };
    host.appendChild(menu.element);
  }

  function menuEntry(id, label, shown, action) {
    var li = element("li", { id: id });
    var button = element("button");
    li.hidden = !shown;
    button.appendChild(element("div", { "class": "menu-item-icon" }));
    button.appendChild(document.createTextNode(" " + label + " "));
    li.appendChild(button);
    li.addEventListener("click", function (event) {
      event.stopPropagation();
      event.preventDefault();
      closeMenu();
      action();
    });
    return li;
  }

  function contextMenu(item) {
    var id = item.id;
    var host = element("share-contextmenu", { "class": "content-menu" });
    var container = element("ul", { id: "context-menu-container", "class": "context-menu-container south" });
    var entries = element("web-contextmenu");
    function nothing() {}

    entries.appendChild(menuEntry("menu-item-launch-btn", "Connect", true, function () { launch(id); }));
    if (!item.omitLogoff) {
      entries.appendChild(menuEntry("menu-item-logoff-btn", "Log Off", item.logoffEnabled, function () {
        loggingOff = item;
        byId("logoffDialog").hidden = !logoffDialog;
      }));
    }
    entries.appendChild(menuEntry("menu-item-reset-btn", "Reset", false, nothing));
    entries.appendChild(menuEntry("menu-item-restart-btn", "Restart", false, nothing));
    entries.appendChild(menuEntry("menu-item-close-btn", "Close", false, nothing));
    container.appendChild(entries);
    host.appendChild(container);
    return host;
  }

  function offerFreshListFullscreen(dialog) {
    freshListFullscreenVisible = true;
    dialog.querySelector("[data-title]").textContent = "Fullscreen";
    dialog.querySelector("[data-message]").textContent = "Click OK to grant permission for full screen";
    dialog.hidden = false;
    record("fullscreen-offered-fresh-list");
  }

  function initLaunchItems() {
    var list = byId("desktop-list");
    var dialog = byId("logoffDialog");

    launchItems().then(function (items) {
      items.forEach(function (item) { list.appendChild(tile(item)); });
      var navigation = performance.getEntriesByType("navigation")[0];
      if (fullscreenOnFreshList && navigation && navigation.type === "reload") {
        fullscreenOnFreshList = false;
        if (fullscreenOnFreshListDelayMs > 0) {
          setTimeout(function () { offerFreshListFullscreen(dialog); }, fullscreenOnFreshListDelayMs);
        } else {
          offerFreshListFullscreen(dialog);
        }
      }
    }).catch(function () {});
    byId("cancelDialogBtn").addEventListener("click", function () {
      dialog.hidden = true;
      if (freshListFullscreenVisible) {
        freshListFullscreenVisible = false;
        record("fullscreen-cancelled-fresh-list");
      }
    });
    byId("okDialogBtn").addEventListener("click", function () {
      dialog.hidden = true;
      if (freshListFullscreenVisible) {
        freshListFullscreenVisible = false;
        record("fullscreen-accepted-fresh-list");
        return;
      }
      var item = loggingOff;
      item.logoffEnabled = false;
      broker("<set-last-user-activity/>");
      if (binaryPost) {
        fetch("/fixture/telemetry", {
          method: "POST",
          headers: { "Content-Type": "application/octet-stream" },
          body: new Uint8Array([0xff, 0xfe, 0x00])
        });
      }
      if (killSessionSync) { killSessionAtOnce(item.id); return; }
      setTimeout(function () { killSession(item.id); }, KILL_SESSION_HOP_MS);
    });
  }

  // --- #/desktop ----------------------------------------------------------------------

  function startWmks() {
    var container = element("div", { id: "wmksContainer" + wmksCount, "class": "wmks" });
    wmksCount += 1;
    container.style.position = "absolute";
    container.style.display = "none";
    var canvas = element("canvas", { id: "mainCanvas", tabindex: "1" });
    canvas.addEventListener("focus", function () {
      if (!fullscreenOnSurfaceClick) { return; }
      byId("dialog").querySelector(".modal-body").textContent = "Enter full screen mode?";
      byId("dialog").hidden = false;
      record("fullscreen-offered-focus");
      fullscreenOnSurfaceClick = false;
    });
    container.appendChild(canvas);
    if (windowsInputHandler !== null) {
      container.addEventListener("keydown", windowsInputHandler);
    }
    if (windowsMouseHandler !== null) {
      container.addEventListener("mousedown", windowsMouseHandler);
    }
    byId("canvas-container").appendChild(container);
    return container;
  }

  function initDesktop() {
    var id = sessionStorage.getItem("desktop");
    var scheme = location.protocol === "https:" ? "wss://" : "ws://";
    var dialog = byId("dialog");
    var mode = "fullscreen";
    var answered = false;
    var sticky = false;
    var wmks = null;
    var runDialog = false;
    var runReadyAt = 0;
    var windowsCommand = "";
    var startMenuOpen = false;
    var inputPrefix = "";

    // The real WMKS binds input handlers to its element, not to the document. Mouse
    // coordinates arrive in the CSS surface box and Windows sees the 1280x720 remote
    // coordinate space, which lets the fixture prove the adapter scaled its clicks.
    windowsMouseHandler = function (event) {
      if (!byId("dialog").hidden) { event.preventDefault(); return; }
      var canvas = byId("mainCanvas");
      var bounds = canvas.getBoundingClientRect();
      var x = (event.clientX - bounds.left) * 1280 / bounds.width;
      var y = (event.clientY - bounds.top) * 720 / bounds.height;
      var near = function (targetX, targetY) {
        return Math.abs(x - targetX) <= 12 && Math.abs(y - targetY) <= 12;
      };
      if (event.button === 2 && near(20, 700)) {
        event.preventDefault();
        record("windows-start-right-click");
        startMenuOpen = true;
        runDialog = false;
        inputPrefix = "Win+X@20,700";
        windowsCommand = "";
        if (fullscreenOnStartClick) {
          fullscreenOnStartClick = false;
          offerFullscreen(false);
        }
        return;
      }
      if (event.button === 0 && startMenuOpen && near(85, 600)) {
        event.preventDefault();
        record("windows-run-click");
        startMenuOpen = false;
        runDialog = true;
        runReadyAt = Date.now() + RUN_DIALOG_READY_MS;
        inputPrefix += "|Run@85,600";
        windowsCommand = "";
      }
    };

    // Keyboard input reaches Windows only after the remote surface has focus.
    windowsInputHandler = function (event) {
      if (!byId("dialog").hidden) { event.preventDefault(); return; }
      if (event.metaKey && event.key.toLowerCase() === "r") {
        event.preventDefault();
        runDialog = true;
        runReadyAt = Date.now() + RUN_DIALOG_READY_MS;
        windowsCommand = "";
        inputPrefix = "Meta+R";
        return;
      }
      if (!runDialog) { return; }
      // Unlike the DOM fixture, Windows needs time to open Run and focus its edit field.
      if (Date.now() < runReadyAt) { event.preventDefault(); return; }
      if (event.ctrlKey && event.key.toLowerCase() === "a") {
        event.preventDefault();
        windowsCommand = "";
        return;
      }
      if (event.key === "Enter") {
        event.preventDefault();
        if (windowsCommand === "shutdown /l") {
          if (!keepDesktopRoute) { location.hash = "#/launchitems"; }
          if (window.blast) { window.blast.close(); }
          post("/fixture/event", {
            name: "windows-sign-out",
            input: inputPrefix + "|" + windowsCommand + "|Enter"
          }, true);
        } else {
          record("windows-input:" + inputPrefix + "|" + windowsCommand + "|Enter");
        }
        runDialog = false;
        return;
      }
      if (event.key.length === 1) { windowsCommand += event.key; }
    };

    // Draws the Run frame measured in the v1.1.6 production screenshot, without localized
    // text: its focused edit field has a blue border, not the old fixture's dark one.
    function drawRunDialog(canvas) {
      var context = canvas.getContext("2d");
      context.fillStyle = "#ffffff";
      context.fillRect(16, 422, 432, 142);
      context.fillStyle = "#f0f0f0";
      context.fillRect(16, 564, 432, 64);
      context.strokeStyle = "#5a5a5a";
      context.strokeRect(16, 422, 432, 206);
      context.fillStyle = "#ffffff";
      context.fillRect(112, 520, 322, 24);
      context.fillStyle = "#0078d7";
      context.fillRect(112, 521, 322, 1);
      context.fillRect(112, 543, 322, 1);
      context.fillStyle = "#ffffff";
      context.fillRect(114, 522, 318, 20);
      context.fillStyle = "#e1e1e1";
      context.fillRect(154, 584, 86, 26);
      context.fillRect(248, 584, 86, 26);
      context.fillRect(344, 584, 86, 26);
    }

    // Draws once per Blast connection: a later answer to an offer must not clear the frame.
    // A delayed initial offer models the live painted desktop arriving before that dialog.
    function draw() {
      behaviour().then(function (portal) {
        var awaitingInitialOffer = showInitialFullscreen && !answered && initialFullscreenDelayMs === 0;
        if (!portal.draw_canvas || awaitingInitialOffer || wmks === null) { return; }
        if (wmks.style.display === "block") { return; }
        var canvas = wmks.querySelector("canvas");
        canvas.width = 1280;
        canvas.height = 720;
        if (portal.paint_desktop) {
          var context = canvas.getContext("2d");
          context.fillStyle = portal.paint_desktop;
          context.fillRect(0, 0, canvas.width, canvas.height);
        }
        if (portal.run_already_open) { drawRunDialog(canvas); }
        if (portal.repaint_desktop && portal.repaint_desktop_after_ms > 0) {
          setTimeout(function () {
            var repaint = canvas.getContext("2d");
            repaint.fillStyle = portal.repaint_desktop;
            repaint.fillRect(0, 0, canvas.width, canvas.height);
          }, portal.repaint_desktop_after_ms);
        }
        wmks.style.display = "block";
        record("desktop-painted");
        if (portal.drop_to_login_after_ms > 0) {
          setTimeout(function () { location.hash = "#/home"; }, portal.drop_to_login_after_ms);
        }
        if (portal.fullscreen_again_after_ms > 0) {
          setTimeout(function () { offerFullscreen(portal.fullscreen_sticks); }, portal.fullscreen_again_after_ms);
        }
      });
    }

    function offerFullscreen(sticks) {
      mode = "fullscreen";
      sticky = sticks === true;
      byId("dialog").querySelector(".modal-body").textContent = "Enter full screen mode?";
      dialog.hidden = false;
      if (sticky) { record("fullscreen-offered-sticky"); } else { record("fullscreen-offered-again"); }
    }

    behaviour().then(function (portal) {
      if (portal.run_already_open) {
        runDialog = true;
        runReadyAt = Date.now();
        inputPrefix = "Existing Run";
      }
      window.blast = new WebSocket(scheme + location.host + portal.blast_path + id + "/");
      window.blast.addEventListener("open", function () { wmks = startWmks(); draw(); });
      window.blast.addEventListener("close", function () {
        if (wmks !== null) { wmks.remove(); wmks = null; }
      });
    });

    function offerInitialFullscreen() {
      dialog.querySelector(".modal-title").textContent = initialDialogTitle;
      var message = dialog.querySelector(".modal-body");
      message.textContent = initialDialogMessage;
      if (omitMessageId) { message.removeAttribute("id"); }
      dialog.hidden = false;
      record("fullscreen-offered-initial");
    }
    if (showInitialFullscreen) {
      if (initialFullscreenDelayMs > 0) {
        setTimeout(offerInitialFullscreen, initialFullscreenDelayMs);
      } else {
        offerInitialFullscreen();
      }
    }
    byId("cancelDialogBtn").addEventListener("click", function () {
      if (sticky) { record("fullscreen-cancel-ignored"); return; }
      dialog.hidden = true;
      if (mode === "fullscreen") { answered = true; record("fullscreen-cancelled").then(draw); }
    });
    byId("okDialogBtn").addEventListener("click", function () {
      dialog.hidden = true;
      sticky = false;
      if (mode === "fullscreen") { answered = true; record("fullscreen-accepted").then(draw); }
      else { killSession(id); }
    });
    byId("sidebar-toggler").addEventListener("click", function () { byId("sidebar").hidden = !byId("sidebar").hidden; });
    byId("sidebar-logout-button").addEventListener("click", function () {
      mode = "logoff";
      byId("dialog").querySelector(".modal-body").textContent = "Log Off Desktop";
      dialog.hidden = false;
    });
  }

  // The bundle's share-contextmenu listens on the document: a click whose target is not
  // the overflow trigger closes the open menu. The overflow button stops its own click.
  document.addEventListener("click", function (event) {
    var target = event.target;
    if (target && target.getAttribute && target.getAttribute("data-id") === "overflow-button") { return; }
    var closing = menu;
    setTimeout(function () { if (menu === closing) { closeMenu(); } }, MENU_CLOSE_MS);
  });
  window.addEventListener("hashchange", render);
  window.addEventListener("beforeunload", function () {
    if (credentialCleanup) { broker("<do-logout/>", true); }
  });
  behaviour().then(function (portal) {
    credentialCleanup = portal.credential_cleanup;
    logoffDialog = portal.logoff_dialog;
    binaryPost = portal.binary_post;
    killSessionSync = portal.kill_session_sync;
    fullscreenOnSurfaceClick = portal.fullscreen_on_surface_click;
    fullscreenOnStartClick = portal.fullscreen_on_start_click;
    fullscreenOnFreshList = portal.fullscreen_on_fresh_list;
    fullscreenOnFreshListDelayMs = portal.fullscreen_on_fresh_list_delay_ms || 0;
    keepDesktopRoute = portal.keep_desktop_route;
    initialFullscreenDelayMs = portal.initial_fullscreen_delay_ms || 0;
    showInitialFullscreen = portal.offer_initial_fullscreen;
    initialDialogTitle = portal.initial_dialog_title;
    omitMessageId = portal.omit_message_id;
    initialDialogMessage = portal.initial_dialog_message;
    // Configuration must precede the first route's asynchronous launch-items read. On a
    // reload, rendering first lets that read win and silently drops the requested dialog.
    render();
  });
}());
