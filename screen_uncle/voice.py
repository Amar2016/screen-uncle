"""Voice output — swappable. macOS `say` is the free default; ElevenLabs is the upgrade.
PrintVoice is the no-audio fallback (CI, Linux, headless)."""

from __future__ import annotations

import platform
import shutil
import subprocess
from typing import Protocol

from .config import VoiceCfg
from .persona import Persona


class Voice(Protocol):
    def say(self, text: str, persona: Persona) -> None: ...


class PrintVoice:
    """No audio — just prints. Always available."""

    def say(self, text: str, persona: Persona) -> None:
        pass  # main.py already prints the line; this is the silent sink.


class SayVoice:
    """macOS `say`. Uses the persona's voice + rate. Non-blocking would risk overlap,
    so we block — lines are short and gated by the cooldown anyway."""

    def say(self, text: str, persona: Persona) -> None:
        subprocess.run(
            ["say", "-v", persona.voice, "-r", str(persona.rate), text],
            check=False,
        )


class ElevenVoice:
    """ElevenLabs TTS for the hero clip. Streams mp3 to a temp file and plays via afplay."""

    def __init__(self, api_key: str, voice_id: str):
        self.api_key, self.voice_id = api_key, voice_id

    def say(self, text: str, persona: Persona) -> None:
        import os
        import tempfile

        import requests

        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{self.voice_id}",
            headers={"xi-api-key": self.api_key, "accept": "audio/mpeg"},
            json={"text": text, "model_id": "eleven_turbo_v2_5"},
            timeout=20,
        )
        r.raise_for_status()
        fd, path = tempfile.mkstemp(suffix=".mp3")
        with os.fdopen(fd, "wb") as f:
            f.write(r.content)
        subprocess.run(["afplay", path], check=False)
        os.unlink(path)


def make_voice(cfg: VoiceCfg) -> Voice:
    if cfg.provider == "print":
        return PrintVoice()
    if cfg.provider == "eleven":
        if cfg.eleven_api_key and cfg.eleven_voice_id:
            return ElevenVoice(cfg.eleven_api_key, cfg.eleven_voice_id)
        print("[voice] eleven selected but key/voice_id missing; falling back.")
    # default: macOS say if available, else print
    if platform.system() == "Darwin" and shutil.which("say"):
        return SayVoice()
    if cfg.provider == "say":
        print("[voice] `say` unavailable (not macOS); printing only.")
    return PrintVoice()
