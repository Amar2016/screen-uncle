# Architecture — the cracked engine

The whole bet in one line: **read the OS, not the screen; detect events locally, not
changes; spend model tokens on wit, not perception.**

## The reframe

The naive build streams video or screenshots to a vision model and asks "what's happening?"
That pays a model — in money and latency — to *recover information the OS already hands you
as text, for free*. Reading `thesis_ch3.docx` off a window title beats OCR-ing it off
pixels: cheaper, more accurate, more private.

So screen-uncle never looks at pixels in the common path. It reads cheap native signals,
distills them to typed events locally, and only buys a model's opinion on *how the
character should react*.

## The pipeline

```
 native OS signals        local + free           local + free            rare + cheap
┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐
│      SENSOR      │──▶│    DETECTORS     │──▶│   RESTRAINT GATE │──▶│      BRAIN       │──▶ VOICE
│  ContextFrame    │   │  typed Events    │   │ should it speak? │   │  one persona line│
└──────────────────┘   └──────────────────┘   └──────────────────┘   └──────────────────┘
   event-driven           deterministic           salience/cooldown      text model, fires
   no polling             rules, no model          /budget/no-repeat      only past the gate
```

### 1. Sensor — what the OS already knows (`sensor.py`)

Event-driven, $0, no pixels. Richest signals first:

| Signal | Source | Why it matters |
|---|---|---|
| frontmost app + **window title** | `NSWorkspace`, `AXUIElement` | ~80% of "what are you doing" as text |
| app-switch events | `NSWorkspace.didActivateApplicationNotification` | the real trigger — not a hash diff |
| active tab url + **tab count** | AppleScript/JXA on Safari/Chrome/Arc | "14 tabs, not one is work" — *counted*, not guessed |
| window list / minimized | `CGWindowListCopyWindowInfo` | what's hidden, what covers what |
| idle seconds | `CGEventSourceSecondsSinceLastEventType` | walked-away vs stuck-staring |
| typing **rate** (not content) | event frequency | furious vs stalled — never keylogged |
| dwell time per context | derived | the killer signal: "45 min, 200 words" = struggling |

Output is a `ContextFrame` — structured metadata, no image.

### 2. Detectors — the cracked part (`detectors.py`)

Deterministic local rules turn frame *transitions* into a handful of **typed events**:
`procrastination_onset`, `return_to_work`, `stuck`, `tab_explosion`, `victory`,
`away`/`return`. No model runs here. The brain never sees a raw frame — only an event like
*"drifted from thesis.docx to YouTube after 40 min."* That's already a great prompt, which
is exactly why a tiny model (even local) is enough.

This is what the naive "fire on screen-changed" approach is missing: you fire on
*semantically interesting transitions*, computed for free.

### 3. Restraint gate — why it feels alive (`restraint.py`)

A character that talks constantly is annoying; one that speaks rarely and lands feels
sentient. Speaking is gated:

- **Salience threshold that rises after every line** and decays over silence → self-quieting.
- **Global cooldown** + **per-event-kind cooldown** → can't nag.
- **Hourly budget** → hard ceiling on chattiness.
- **No-repeat memory** (word-overlap check vs the last N lines) → never echoes itself.

All pure logic with an injected clock — deterministic and testable.

### 4. Brain — the only thing worth paying for (`brain.py`)

Text-in, one-line-out. Swappable: **Ollama** (free/local/private, the default),
**OpenRouter** (sharper wit, pennies — it fires rarely), **Scripted** (zero-dep fallback so
it's never mute). Input is already distilled text, so a small model performs well.

### 5. Voice (`voice.py`)

macOS `say` (free) by default; ElevenLabs for the hero clip.

## Why "live" without a streaming bill

The instant feeling comes from **event-driven latency** — an app-switch becomes a spoken
line in under two seconds because there's no vision round-trip — not from streaming. True
streaming video+voice (e.g. Gemini Live, billed per minute) is reserved for the on-demand
hero-clip barge-in moment, never the everyday loop.

## Privacy

Default-private: nothing leaves the machine when the brain is local. When the frontmost app
is a password manager / keychain (configurable bundle-id list), the frame is blanked — no
title, no context, no reaction. Typing is sensed as *rate*, never content.

## Swappability is the product

Brain, voice, and persona are all seams. Personas are plain markdown files — add one by
dropping a file, fork and share your own. The engine stays the same; the character is data.
