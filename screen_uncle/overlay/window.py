"""Transparent, always-on-top, click-through overlay window for the character.

macOS only. Builds a borderless NSWindow that:
  - paints no background (the WKWebView's HTML is the only visible pixels),
  - floats above normal windows and joins every Space,
  - ignores mouse events so clicks pass through to whatever's behind it.

The overlay renders overlay.html — a procedural SVG rig driven by the JS
`window.uncle` API (setState / say / emote / gesture / lookAt). Python reaches
that API two ways:

  - the gaze feed polls the global cursor and calls lookAt() at ~20fps, so the
    eyes track the mouse even though the window is click-through;
  - an OverlayController lets the event pipeline (running on a worker thread)
    queue setState/say/gesture calls that are flushed onto the AppKit main
    thread — WKWebView.evaluateJavaScript must run on the main thread.

This is the bridge seam: swap overlay.html for a rigged Rive .riv later and only
the JS strings below change; the Python pipeline stays identical.
"""

from __future__ import annotations

import json
import os
import queue
import threading
from collections.abc import Callable

import Cocoa
import WebKit
from Foundation import NSURL, NSMakeRect

_HTML = os.path.join(os.path.dirname(__file__), "overlay.html")

# Strong refs so AppKit objects aren't garbage-collected out from under the run loop.
_REFS: list = []

# Character box, anchored bottom-right of the main screen.
_W, _H = 260, 300
_MARGIN = 24

# How often we sample the global cursor and push it into the webview. ~20fps is
# plenty — the JS side lerps/springs between samples so the eyes still track smoothly.
_GAZE_HZ = 20.0
# How often the main thread drains queued state/say commands from worker threads.
_DRAIN_HZ = 20.0

# event kind -> overlay state. The character's expression matches the event;
# say() layers the talking mouth on top of whichever emotion is set.
STATE_FOR_EVENT = {
    "victory": "proud",
    "return_to_work": "proud",
    "return": "talk",
    "procrastination_onset": "disappointed",
    "stuck": "disappointed",
    "tab_explosion": "disappointed",
    "away": "idle",
}


class OverlayController:
    """Thread-safe handle the event pipeline uses to drive the character.

    Worker threads call set_state/say/gesture, which enqueue commands; a main-thread
    NSTimer drains them and runs the JS (evaluateJavaScript is main-thread-only).
    """

    def __init__(self, web: "WebKit.WKWebView") -> None:
        self._web = web
        self._q: "queue.Queue[str]" = queue.Queue()

    # --- worker-thread API (enqueue only; never touches the webview directly) ---
    def set_state(self, state: str) -> None:
        self._q.put(f"window.uncle && window.uncle.setState({json.dumps(state)})")

    def say(self, text: str, ms: int = 3500) -> None:
        self._q.put(f"window.uncle && window.uncle.say({json.dumps(text)}, {int(ms)})")

    def gesture(self, name: str, ms: int = 1500) -> None:
        self._q.put(f"window.uncle && window.uncle.gesture({json.dumps(name)}, {int(ms)})")

    def emote(self, name: str) -> None:
        self._q.put(f"window.uncle && window.uncle.emote({json.dumps(name)})")

    # --- main-thread drain (called by the NSTimer below) ---
    def _drain(self, _timer) -> None:
        while True:
            try:
                js = self._q.get_nowait()
            except queue.Empty:
                return
            self._web.evaluateJavaScript_completionHandler_(js, None)


def _build_window() -> tuple["Cocoa.NSWindow", "WebKit.WKWebView"]:
    screen = Cocoa.NSScreen.mainScreen().frame()
    x = screen.size.width - _W - _MARGIN
    y = _MARGIN  # Cocoa origin is bottom-left
    rect = NSMakeRect(x, y, _W, _H)

    win = Cocoa.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        rect,
        Cocoa.NSWindowStyleMaskBorderless,
        Cocoa.NSBackingStoreBuffered,
        False,
    )
    win.setOpaque_(False)
    win.setBackgroundColor_(Cocoa.NSColor.clearColor())
    win.setHasShadow_(False)
    win.setIgnoresMouseEvents_(True)          # click-through
    win.setLevel_(Cocoa.NSStatusWindowLevel)  # above normal app windows
    win.setCollectionBehavior_(
        Cocoa.NSWindowCollectionBehaviorCanJoinAllSpaces
        | Cocoa.NSWindowCollectionBehaviorStationary
        | Cocoa.NSWindowCollectionBehaviorFullScreenAuxiliary
    )

    config = WebKit.WKWebViewConfiguration.alloc().init()
    web = WebKit.WKWebView.alloc().initWithFrame_configuration_(
        NSMakeRect(0, 0, _W, _H), config
    )
    web.setValue_forKey_(False, "drawsBackground")  # transparent webview
    url = NSURL.fileURLWithPath_(_HTML)
    web.loadFileURL_allowingReadAccessToURL_(url, url.URLByDeletingLastPathComponent())

    win.setContentView_(web)
    win.orderFrontRegardless()
    _REFS.extend([win, web, config])  # keep alive
    return win, web


def _start_gaze_feed(win: "Cocoa.NSWindow", web: "WebKit.WKWebView") -> None:
    """Poll the global cursor and feed it to the overlay so the eyes track it.

    The overlay is click-through (setIgnoresMouseEvents_), so JS never sees a
    mousemove — we have to read the cursor ourselves. NSEvent.mouseLocation() is
    in screen coords with a bottom-left origin; convert to the webview's
    top-left window space before handing it to window.uncle.lookAt().
    """

    def _tick(_timer) -> None:
        p = Cocoa.NSEvent.mouseLocation()          # screen coords, bottom-left origin
        frame = win.frame()
        wx = p.x - frame.origin.x                  # left edge -> 0
        wy = (frame.origin.y + frame.size.height) - p.y  # flip to top-left origin
        web.evaluateJavaScript_completionHandler_(
            "window.uncle && window.uncle.lookAt(%f, %f)" % (wx, wy), None
        )

    timer = Cocoa.NSTimer.scheduledTimerWithTimeInterval_repeats_block_(
        1.0 / _GAZE_HZ, True, _tick
    )
    _REFS.append(timer)  # keep alive


def run_overlay(producer: Callable[[OverlayController], None] | None = None) -> None:
    """Blocking. Runs the AppKit event loop until the process is killed.

    If `producer` is given, it's called on a daemon worker thread with an
    OverlayController — that's where the sensor/brain loop lives, driving the
    character's state and speech while the run loop keeps the window alive.
    """
    app = Cocoa.NSApplication.sharedApplication()
    app.setActivationPolicy_(Cocoa.NSApplicationActivationPolicyAccessory)  # no Dock icon
    win, web = _build_window()  # strong refs held in _REFS
    _start_gaze_feed(win, web)

    ctrl = OverlayController(web)
    drain = Cocoa.NSTimer.scheduledTimerWithTimeInterval_repeats_block_(
        1.0 / _DRAIN_HZ, True, ctrl._drain
    )
    _REFS.append(drain)

    if producer is not None:
        threading.Thread(target=producer, args=(ctrl,), daemon=True).start()

    app.run()
