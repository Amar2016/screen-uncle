"""Load a persona from a markdown file. A persona is data, not code — drop a file in
personas/ and it works. Format: YAML frontmatter + '## System' + '## Examples' sections.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import yaml

PERSONA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "personas")


@dataclass
class Persona:
    name: str
    voice: str = "Rishi"
    rate: int = 180
    base_threshold: float = 0.55
    cooldown_secs: float = 90.0
    system: str = ""
    # kind -> list of example lines, used by ScriptedBrain and as few-shot for LLM brains
    examples: dict[str, list[str]] = field(default_factory=dict)

    def example_lines(self, kind: str) -> list[str]:
        return self.examples.get(kind, [])

    def all_example_lines(self) -> list[str]:
        out: list[str] = []
        for lines in self.examples.values():
            out.extend(lines)
        return out


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        return yaml.safe_load(fm) or {}, body
    return {}, text


def _parse_sections(body: str) -> dict[str, str]:
    """Split markdown body into {section_title_lower: content} on '## ' headers."""
    sections: dict[str, str] = {}
    current = None
    buf: list[str] = []
    for line in body.splitlines():
        if line.startswith("## "):
            if current is not None:
                sections[current] = "\n".join(buf).strip()
            current = line[3:].strip().lower()
            buf = []
        elif current is not None:
            buf.append(line)
    if current is not None:
        sections[current] = "\n".join(buf).strip()
    return sections


def _parse_examples(block: str) -> dict[str, list[str]]:
    """Each line: 'event_kind | the spoken line'."""
    examples: dict[str, list[str]] = {}
    for raw in block.splitlines():
        line = raw.strip()
        if not line or "|" not in line:
            continue
        kind, _, text = line.partition("|")
        examples.setdefault(kind.strip(), []).append(text.strip())
    return examples


def load_persona(name: str, persona_dir: str = PERSONA_DIR) -> Persona:
    path = os.path.join(persona_dir, f"{name}.md")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"persona '{name}' not found at {path}. Available: "
            + ", ".join(sorted(p[:-3] for p in os.listdir(persona_dir) if p.endswith(".md")))
        )
    with open(path, encoding="utf-8") as f:
        text = f.read()
    fm, body = _parse_frontmatter(text)
    sections = _parse_sections(body)
    return Persona(
        name=fm.get("name", name),
        voice=fm.get("voice", "Rishi"),
        rate=int(fm.get("rate", 180)),
        base_threshold=float(fm.get("base_threshold", 0.55)),
        cooldown_secs=float(fm.get("cooldown_secs", 90)),
        system=sections.get("system", ""),
        examples=_parse_examples(sections.get("examples", "")),
    )
