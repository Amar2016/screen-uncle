"""Sensing layer — turns the live OS into a stream of (clock, Event) pairs.

Two implementations:
  - FakeSensor : a scripted session, for `--demo` and the hero clip. Works everywhere.
  - MacSensor  : the real native sensor (Phase 2 — not yet implemented).

Each yields (now, Event) where `now` is a monotonic-seconds clock the restraint engine
uses for cooldowns. FakeSensor advances `now` faster than wall-clock so a 25-second clip
can portray an hour of drifting without the cooldown swallowing every line.
"""

from __future__ import annotations

import time
from collections.abc import Iterator

from .events import ContextFrame, Event


class FakeSensor:
    """A believable focus-session arc: grind -> drift -> nag -> return -> small win."""

    SCRIPT = [
        # (real_sleep_secs, sim_advance_secs, Event)
        (0.5, 0, Event(
            kind="stuck", salience=0.72,
            context=ContextFrame(app="Pages", window_title="thesis_ch3.docx",
                                 dwell_secs=1480, idle_secs=40),
            detail="Same document open a long time, barely any new text.")),
        (2.5, 130, Event(
            kind="procrastination_onset", salience=0.88,
            context=ContextFrame(app="Safari", bundle_id="com.apple.Safari",
                                 window_title="YouTube — lofi hip hop radio",
                                 url="youtube.com/watch", tab_count=14, dwell_secs=20),
            detail="Just switched from the thesis to YouTube. 14 tabs open.")),
        (2.5, 95, Event(
            kind="tab_explosion", salience=0.6,
            context=ContextFrame(app="Safari", window_title="YouTube — lofi hip hop radio",
                                 tab_count=17),
            detail="Tab count keeps climbing.")),
        (2.5, 140, Event(
            kind="return_to_work", salience=0.82,
            context=ContextFrame(app="Pages", window_title="thesis_ch3.docx",
                                 dwell_secs=15),
            detail="Came back to the thesis and started typing.")),
        (2.5, 150, Event(
            kind="victory", salience=0.7,
            context=ContextFrame(app="Pages", window_title="thesis_ch3.docx",
                                 dwell_secs=900),
            detail="Wrote a solid stretch and saved.")),
    ]

    def stream(self) -> Iterator[tuple[float, Event]]:
        now = 0.0
        for real_sleep, advance, event in self.SCRIPT:
            time.sleep(real_sleep)
            now += advance
            yield now, event


class MacSensor:
    """Real native sensing — Phase 2.

    Plan (no pixels, all cheap OS signals):
      - NSWorkspace.didActivateApplicationNotification -> app-switch events (event-driven)
      - AXUIElement on the frontmost app          -> window title (the richest signal)
      - AppleScript/JXA on Safari/Chrome/Arc      -> active tab url + tab_count
      - CGWindowListCopyWindowInfo                -> window list, minimized_count
      - CGEventSourceSecondsSinceLastEventType    -> idle_secs (walked-away detection)
      - keystroke RATE only (not content)         -> stuck vs furious-typing
    Build a rolling buffer of ContextFrames; hand consecutive frames to detectors.detect().
    Blank the frame entirely when the frontmost bundle id is in config.blind_bundle_ids.
    """

    def stream(self) -> Iterator[tuple[float, Event]]:
        raise NotImplementedError(
            "MacSensor is Phase 2. Run with --demo for the scripted session. "
            "See the docstring above for the native sensing plan."
        )
