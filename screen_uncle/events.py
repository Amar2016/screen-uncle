"""The structured substrate the brain reacts to.

Core idea: the screen is never sent as pixels. The sensor distills it to a ContextFrame
(cheap OS metadata), and a detector turns transitions between frames into a typed Event.
The brain only ever sees an Event — a short, already-meaningful description.
"""

from __future__ import annotations

from dataclasses import dataclass, field


# The kinds of thing worth reacting to. Detectors (Phase 2) emit these; the persona
# example files key their lines off the same strings.
EVENT_KINDS = (
    "procrastination_onset",  # work/study context -> entertainment, past a dwell threshold
    "return_to_work",         # entertainment -> work context
    "stuck",                  # same work window, long dwell, low typing novelty
    "tab_explosion",          # browser tab count crossed a threshold
    "victory",                # closed a long-struggled doc / committed / sent
    "away",                   # idle crossed the "walked away" threshold
    "return",                 # came back from idle
)


@dataclass
class ContextFrame:
    """One snapshot of what the OS knows. No pixels. All cheap native signals."""

    app: str                          # frontmost app name
    window_title: str                 # AX window title — the single richest signal
    bundle_id: str = ""               # frontmost bundle id (used for privacy blanking)
    url: str | None = None            # active browser tab url, if any
    tab_count: int | None = None      # open tabs in the frontmost browser
    idle_secs: float = 0.0            # seconds since last keyboard/mouse event
    dwell_secs: float = 0.0           # seconds focused on this window/title
    recent_apps: list[str] = field(default_factory=list)
    minimized_count: int = 0

    def short(self) -> str:
        """Compact human string fed to the brain alongside the event kind."""
        bits = [f"app={self.app}", f'title="{self.window_title}"']
        if self.url:
            bits.append(f"url={self.url}")
        if self.tab_count is not None:
            bits.append(f"tabs={self.tab_count}")
        if self.dwell_secs:
            bits.append(f"dwell={int(self.dwell_secs)}s")
        if self.idle_secs:
            bits.append(f"idle={int(self.idle_secs)}s")
        return " ".join(bits)


@dataclass
class Event:
    """A typed, salient transition. The only thing the brain is asked to react to."""

    kind: str            # one of EVENT_KINDS
    salience: float      # 0..1 — detector's base "how worth-it is this" score
    context: ContextFrame
    detail: str = ""     # optional extra natural-language hint for the brain
