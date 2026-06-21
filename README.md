# screen-uncle

A desktop companion that watches what you're doing — and reacts out loud, in persona.

A little character sits in the corner. When you drift to YouTube, rewrite the same email
for an hour, or finally open the doc, it says **one short line** in voice:

> *"Beta, 14 tabs and not one is work."*

Swap the persona and it becomes a drill sergeant, a study coach, a monk, a hype-man, or
your most disappointed-but-proud `fufaji`.

## Why it's different

Most "AI watches your screen" toys stream video to a vision model — slow, pricey, creepy.
**screen-uncle reads the OS instead.** macOS already knows your focused window, its title,
your open tabs, how long you've been staring, and whether you walked away. A local rules
engine turns that firehose into rare *typed events* — *"drifted to YouTube after 40 min on
the thesis"* — and only those events buy **one cheap line of persona wit**.

- **No pixels leave your machine** by default.
- **Feels live** because an app-switch becomes a spoken line in under two seconds — not
  because anything is streaming.
- **Perception is a free OS API. You only pay for the personality.**

Full writeup: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## The restraint engine (what makes it feel alive)

A character that talks constantly is annoying. One that speaks rarely and lands feels
sentient. So: silence by default, a cooldown so it can't nag, a per-event salience gate
that *rises* every time it speaks (self-quieting), an hourly budget, and a no-repeat memory.

## Quickstart

```bash
git clone https://github.com/Amar2016/screen-uncle
cd screen-uncle
pip install -r requirements.txt

# Hear it immediately — scripted demo event, zero setup:
python -m screen_uncle --demo
```

The demo works with **nothing installed** (falls back to scripted persona lines + macOS
`say`). For real, generated wit, point it at a brain:

```bash
# Free + local + private (recommended default):
brew install ollama && ollama pull llama3.2
python -m screen_uncle --demo            # auto-detects Ollama

# Or sharper wit via API:
cp config.example.yaml config.yaml       # set brain: openrouter + your key
```

## Swap the persona

```bash
python -m screen_uncle --demo --persona sergeant
python -m screen_uncle --demo --persona study-coach
```

Personas are just markdown files in [`personas/`](personas/). Add one by dropping a file —
no code. Fork and share your own.

## Status

Phase 1 (this) — runnable end-to-end on a **faked** event: pipe proves out
(event → restraint → brain → voice). Phase 2 wires the real native macOS sensor
(`NSWorkspace` focus events, `AXUIElement` window titles, `CGWindowListCopyWindowInfo`,
browser tab introspection). See `screen_uncle/sensor.py`.

## License

MIT — see [LICENSE](LICENSE).
