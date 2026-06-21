"""Event detectors — Phase 2.

The cracked part of the engine: deterministic, local rules that turn raw ContextFrame
transitions into a small number of *typed, salient* Events. The brain never sees frames,
only the Events these emit — which is why a tiny/cheap model is enough and why almost
nothing needs pixels.

Classifying an app/window as work vs entertainment is a small local lookup (bundle id +
title keywords), tunable per user. Salience is computed from how strong the signal is
(e.g. longer dwell before drifting -> higher salience).

Phase 1 ships the contract; FakeSensor emits Events directly so the rest of the pipe is
provable without this. Phase 2 fills in the bodies against MacSensor's frame stream.
"""

from __future__ import annotations

from .events import ContextFrame, Event

# Rough starting taxonomy — refined per user in Phase 2.
ENTERTAINMENT_HINTS = ("youtube", "netflix", "reddit", "instagram", "twitter", "x.com")
WORK_HINTS = ("docx", "thesis", ".py", ".ts", "stripe", "linear", "gmail — compose")


def is_entertainment(frame: ContextFrame) -> bool:
    blob = f"{frame.app} {frame.window_title} {frame.url or ''}".lower()
    return any(h in blob for h in ENTERTAINMENT_HINTS)


def is_work(frame: ContextFrame) -> bool:
    blob = f"{frame.app} {frame.window_title}".lower()
    return any(h in blob for h in WORK_HINTS)


def detect(prev: ContextFrame | None, cur: ContextFrame) -> Event | None:
    """Phase 2: emit a typed Event for a salient transition, else None.

    Sketch of the rules to implement:
      - prev work + cur entertainment + prev.dwell_secs > N  -> procrastination_onset
      - prev entertainment + cur work                        -> return_to_work
      - cur work + cur.dwell_secs > 20*60 + low typing rate  -> stuck
      - cur.tab_count crosses a threshold                    -> tab_explosion
      - cur.idle_secs crosses away/return thresholds         -> away / return
    """
    raise NotImplementedError("detectors.detect is Phase 2. Use --demo for now.")
