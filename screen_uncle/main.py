"""Entry point. Wires sensor -> restraint gate -> brain -> voice.

    python -m screen_uncle --demo                  # scripted session, hear it now
    python -m screen_uncle --demo --persona sergeant
    python -m screen_uncle                          # live (Phase 2 — needs MacSensor)
"""

from __future__ import annotations

import argparse

from .brain import make_brain
from .config import load_config
from .persona import load_persona
from .restraint import RestraintGate
from .sensor import FakeSensor, MacSensor
from .voice import make_voice


def run(demo: bool, persona_override: str | None, config_path: str | None) -> None:
    cfg = load_config(config_path) if config_path else load_config()
    if persona_override:
        cfg.persona = persona_override

    persona = load_persona(cfg.persona)
    brain = make_brain(cfg.brain)
    voice = make_voice(cfg.voice)
    gate = RestraintGate(persona, cfg.restraint)
    sensor = FakeSensor() if demo else MacSensor()

    blind = set(cfg.blind_bundle_ids)
    print(f"screen-uncle :: persona={persona.name} brain={cfg.brain.provider} "
          f"voice={cfg.voice.provider}{' [demo]' if demo else ''}\n")

    for now, event in sensor.stream():
        # Privacy: never react to (or send) anything while a blinded app is frontmost.
        if event.context.bundle_id in blind:
            continue
        if not gate.should_speak(event, now):
            continue
        line = brain.react(event, persona, list(gate.recent_lines))
        if not gate.accept_line(line):
            continue
        print(f"[{persona.name}] {line}")
        voice.say(line, persona)
        gate.register(line, event, now)


def main() -> None:
    p = argparse.ArgumentParser(prog="screen_uncle", description="desktop companion")
    p.add_argument("--demo", action="store_true",
                   help="run a scripted session (no native sensor needed)")
    p.add_argument("--persona", help="persona name (file in personas/)")
    p.add_argument("--config", help="path to a config.yaml")
    args = p.parse_args()
    try:
        run(args.demo, args.persona, args.config)
    except NotImplementedError as e:
        p.error(str(e))
    except KeyboardInterrupt:
        print("\nbye.")


if __name__ == "__main__":
    main()
