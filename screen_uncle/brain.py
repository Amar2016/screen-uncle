"""The persona brain — turns a typed Event into one short spoken line.

Swappable by design (people should be able to try it with whatever they have):
  - ScriptedBrain  : zero-dep, replays persona example lines. Always works.
  - OllamaBrain    : free, local, private. Distilled text in -> witty line out.
  - OpenRouterBrain: API, sharper wit, pennies (fires rarely).

The factory falls back to ScriptedBrain if the chosen provider is unreachable, so the
companion never goes silent on a bare machine.
"""

from __future__ import annotations

import random
from typing import Protocol

import requests

from .config import BrainCfg
from .events import Event
from .persona import Persona

# How the line is constrained — shared across LLM brains.
_RULES = (
    "Output EXACTLY one short line of dialogue, in character. No quotes, no narration, "
    "no stage directions, no emoji. React to the specific thing on screen. Be brief."
)


def _prompt(event: Event, persona: Persona, recent: list[str]) -> tuple[str, str]:
    few_shot = "\n".join(
        f"- ({k}) {ln}" for k in persona.examples for ln in persona.examples[k]
    )
    system = f"{persona.system}\n\n{_RULES}\n\nExamples of your voice:\n{few_shot}"
    avoid = ("\nDo NOT repeat or closely echo these recent lines:\n"
             + "\n".join(f"- {r}" for r in recent)) if recent else ""
    user = (
        f"Event: {event.kind}\n"
        f"On screen: {event.context.short()}\n"
        f"{event.detail}{avoid}\n\n"
        "Your one line:"
    )
    return system, user


def _clean(text: str) -> str:
    """LLMs love to wrap lines in quotes or add a second sentence. Take the first line."""
    line = (text or "").strip().splitlines()[0] if text.strip() else ""
    return line.strip().strip('"').strip("'").strip()


class Brain(Protocol):
    def react(self, event: Event, persona: Persona, recent: list[str]) -> str | None: ...


class ScriptedBrain:
    """Replays a persona example line for the event kind. No model, no network."""

    def react(self, event: Event, persona: Persona, recent: list[str]) -> str | None:
        pool = persona.example_lines(event.kind) or persona.all_example_lines()
        fresh = [ln for ln in pool if ln not in recent] or pool
        return random.choice(fresh) if fresh else None


class OllamaBrain:
    def __init__(self, model: str, url: str):
        self.model, self.url = model, url.rstrip("/")

    def react(self, event: Event, persona: Persona, recent: list[str]) -> str | None:
        system, user = _prompt(event, persona, recent)
        r = requests.post(
            f"{self.url}/api/chat",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "stream": False,
                "options": {"temperature": 0.9, "num_predict": 40},
            },
            timeout=20,
        )
        r.raise_for_status()
        return _clean(r.json()["message"]["content"])


class OpenRouterBrain:
    def __init__(self, model: str, api_key: str):
        self.model, self.api_key = model, api_key

    def react(self, event: Event, persona: Persona, recent: list[str]) -> str | None:
        system, user = _prompt(event, persona, recent)
        r = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": 0.9,
                "max_tokens": 40,
            },
            timeout=20,
        )
        r.raise_for_status()
        return _clean(r.json()["choices"][0]["message"]["content"])


class _Fallback:
    """Tries `primary`; on any error, silently uses ScriptedBrain so we never go mute."""

    def __init__(self, primary: Brain, label: str):
        self.primary, self.label = primary, label
        self.scripted = ScriptedBrain()
        self._warned = False

    def react(self, event: Event, persona: Persona, recent: list[str]) -> str | None:
        try:
            line = self.primary.react(event, persona, recent)
            if line:
                return line
        except Exception as e:  # noqa: BLE001 — degrade gracefully, never crash the loop
            if not self._warned:
                print(f"[brain] {self.label} unreachable ({e}); using scripted lines.")
                self._warned = True
        return self.scripted.react(event, persona, recent)


def make_brain(cfg: BrainCfg) -> Brain:
    if cfg.provider == "scripted":
        return ScriptedBrain()
    if cfg.provider == "ollama":
        return _Fallback(OllamaBrain(cfg.ollama_model, cfg.ollama_url), "ollama")
    if cfg.provider == "openrouter":
        if not cfg.openrouter_api_key:
            print("[brain] no OpenRouter key; using scripted lines.")
            return ScriptedBrain()
        return _Fallback(
            OpenRouterBrain(cfg.openrouter_model, cfg.openrouter_api_key), "openrouter"
        )
    print(f"[brain] unknown provider '{cfg.provider}'; using scripted lines.")
    return ScriptedBrain()
