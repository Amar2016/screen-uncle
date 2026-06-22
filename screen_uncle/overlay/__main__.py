"""`python -m screen_uncle.overlay` — the visible character window.

    python -m screen_uncle.overlay              # just the character (gaze-tracks the cursor)
    python -m screen_uncle.overlay --demo       # character reacts to a scripted session,
                                                #   end-to-end: sensor -> gate -> brain ->
                                                #   expression + speech bubble + voice
    python -m screen_uncle.overlay --demo --persona sergeant

The --demo path runs the SAME pipeline as `python -m screen_uncle --demo`, but
instead of only printing/speaking it also drives the on-screen character: each
spoken line sets the matching expression (STATE_FOR_EVENT), pops the speech
bubble, plays the voice, then settles back to idle.
"""

from __future__ import annotations

import argparse
import time

from ..brain import make_brain
from ..config import load_config
from ..persona import load_persona
from ..restraint import RestraintGate
from ..sensor import FakeSensor
from ..voice import make_voice
from .window import STATE_FOR_EVENT, OverlayController, run_overlay


def _make_demo_producer(persona_override: str | None):
    """Build the worker that drives the character from the scripted FakeSensor."""

    def producer(ctrl: OverlayController) -> None:
        cfg = load_config()
        if persona_override:
            cfg.persona = persona_override
        persona = load_persona(cfg.persona)
        brain = make_brain(cfg.brain)
        voice = make_voice(cfg.voice)
        gate = RestraintGate(persona, cfg.restraint)

        time.sleep(1.2)  # let the webview finish loading before the first line
        for now, event in FakeSensor().stream():
            if not gate.should_speak(event, now):
                continue
            line = brain.react(event, persona, list(gate.recent_lines))
            if not gate.accept_line(line):
                continue
            print(f"[{persona.name}] ({event.kind}) {line}")
            ctrl.set_state(STATE_FOR_EVENT.get(event.kind, "talk"))
            ctrl.say(line)
            gate.register(line, event, now)
            voice.say(line, persona)        # blocks until the line finishes
            time.sleep(0.4)
            ctrl.set_state("idle")          # settle the expression back

    return producer


def main() -> None:
    p = argparse.ArgumentParser(
        prog="screen_uncle.overlay", description="on-screen animated character"
    )
    p.add_argument("--demo", action="store_true",
                   help="drive the character from a scripted session")
    p.add_argument("--persona", help="persona name (file in personas/)")
    args = p.parse_args()
    producer = _make_demo_producer(args.persona) if args.demo else None
    try:
        run_overlay(producer)
    except KeyboardInterrupt:
        print("\nbye.")


if __name__ == "__main__":
    main()
