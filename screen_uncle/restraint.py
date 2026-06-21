"""The restraint engine — what makes the character feel alive instead of annoying.

Speaking is gated, not automatic. An event must clear a salience threshold that *rises*
right after every line (so the character self-quiets) and decays back over silence. On top:
a global cooldown, a per-event-kind cooldown, an hourly budget, and a no-repeat memory.

Pure logic. The clock is injected (`now` is a monotonic seconds float) so it's testable
and deterministic — no wall-clock calls in here.
"""

from __future__ import annotations

from collections import deque

from .config import RestraintCfg
from .events import Event
from .persona import Persona


def _norm(s: str) -> set[str]:
    return {w for w in "".join(c.lower() if c.isalnum() else " " for c in s).split() if w}


def _too_similar(a: str, b: str) -> bool:
    """Jaccard word overlap — cheap no-repeat guard without embeddings."""
    wa, wb = _norm(a), _norm(b)
    if not wa or not wb:
        return a.strip().lower() == b.strip().lower()
    return len(wa & wb) / len(wa | wb) >= 0.6


class RestraintGate:
    def __init__(self, persona: Persona, cfg: RestraintCfg):
        self.persona = persona
        self.cfg = cfg
        self._last_spoke_at: float | None = None
        self._last_kind_at: dict[str, float] = {}
        self._spoken_at: deque[float] = deque()       # timestamps within the rolling hour
        self.recent_lines: deque[str] = deque(maxlen=cfg.norepeat_window)

    def _threshold(self, now: float) -> float:
        """Base threshold + a decaying penalty from how recently we last spoke."""
        base = max(self.cfg.base_threshold, self.persona.base_threshold)
        if self._last_spoke_at is None:
            return base
        elapsed = now - self._last_spoke_at
        decay = 0.5 ** (elapsed / self.cfg.penalty_halflife_secs)
        return min(0.99, base + self.cfg.speak_penalty * decay)

    def _budget_left(self, now: float) -> bool:
        while self._spoken_at and now - self._spoken_at[0] > 3600:
            self._spoken_at.popleft()
        return len(self._spoken_at) < self.cfg.hourly_budget

    def should_speak(self, event: Event, now: float) -> bool:
        """Pre-brain gate: cooldowns, budget, salience vs the rising threshold."""
        if self._last_spoke_at is not None:
            if now - self._last_spoke_at < self.cfg.global_cooldown_secs:
                return False
        last_kind = self._last_kind_at.get(event.kind)
        if last_kind is not None and now - last_kind < self.persona.cooldown_secs:
            return False
        if not self._budget_left(now):
            return False
        return event.salience >= self._threshold(now)

    def accept_line(self, line: str) -> bool:
        """Post-brain gate: reject empty or near-duplicate lines."""
        line = (line or "").strip()
        if not line:
            return False
        return not any(_too_similar(line, prev) for prev in self.recent_lines)

    def register(self, line: str, event: Event, now: float) -> None:
        """Record that we actually spoke — drives cooldowns, budget, no-repeat."""
        self._last_spoke_at = now
        self._last_kind_at[event.kind] = now
        self._spoken_at.append(now)
        self.recent_lines.append(line.strip())
