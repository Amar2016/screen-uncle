"""Config loading with sane defaults. An absent or empty config.yaml is valid —
every value falls back. API keys may also come from the environment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import yaml

ROOT = os.path.dirname(os.path.dirname(__file__))
DEFAULT_PATH = os.path.join(ROOT, "config.yaml")


@dataclass
class BrainCfg:
    provider: str = "ollama"
    ollama_model: str = "llama3.2"
    ollama_url: str = "http://localhost:11434"
    openrouter_model: str = "anthropic/claude-3.5-haiku"
    openrouter_api_key: str = ""


@dataclass
class VoiceCfg:
    provider: str = "say"
    eleven_api_key: str = ""
    eleven_voice_id: str = ""


@dataclass
class RestraintCfg:
    global_cooldown_secs: float = 75.0
    hourly_budget: int = 20
    base_threshold: float = 0.55
    speak_penalty: float = 0.25
    penalty_halflife_secs: float = 240.0
    norepeat_window: int = 8


@dataclass
class Config:
    persona: str = "uncle"
    brain: BrainCfg = field(default_factory=BrainCfg)
    voice: VoiceCfg = field(default_factory=VoiceCfg)
    restraint: RestraintCfg = field(default_factory=RestraintCfg)
    blind_bundle_ids: list[str] = field(default_factory=list)


def _sub(cls, data: dict, key: str):
    return cls(**{k: v for k, v in (data.get(key) or {}).items() if v is not None})


def load_config(path: str = DEFAULT_PATH) -> Config:
    data: dict = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}

    cfg = Config(
        persona=data.get("persona", "uncle"),
        brain=_sub(BrainCfg, data, "brain"),
        voice=_sub(VoiceCfg, data, "voice"),
        restraint=_sub(RestraintCfg, data, "restraint"),
        blind_bundle_ids=(data.get("privacy") or {}).get("blind_bundle_ids", []),
    )

    # Env overrides for secrets so keys never need to live in a file.
    cfg.brain.openrouter_api_key = (
        os.environ.get("OPENROUTER_API_KEY") or cfg.brain.openrouter_api_key
    )
    cfg.voice.eleven_api_key = (
        os.environ.get("ELEVENLABS_API_KEY") or cfg.voice.eleven_api_key
    )
    return cfg
