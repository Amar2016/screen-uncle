# ADR 0001 — Character renderer: procedural SVG now, Rive as the art-ceiling upgrade

**Status:** accepted · **Date:** 2026-06-22

## Context

The character must feel *alive*, not be a slideshow of pre-rendered frames: blink,
facial expressions, eyes that track the cursor, head tilts, expressive arm gestures,
breathing. It renders inside a WKWebView (HTML/canvas), offline, from a `file://` URL.
Hard constraint: **no professional artist** on the team today, and the maintainer does
not draw. The renderer choice shapes the art pipeline, so it is near-irreversible.

Candidates evaluated (web research, 2025–2026):

| Option | Real-time look-at / emotion blend | Art you must produce | Verdict |
|---|---|---|---|
| **Rive** (`@rive-app/canvas`) | ✅ native state-machine inputs + bone look-at | vector art **drawable inside Rive itself** | highest ceiling a non-artist can still author solo |
| **Live2D Cubism** (`pixi-live2d-display`) | ✅ best-in-class (`model.focus`, ParamAngleX…) | **requires a layered PSD of finished art** | best feel, but assumes an artist + revenue-gated license |
| **Lottie** (`lottie-web`) | ❌ timeline player; look-at/blend are hacks | After Effects comp | rejected — not interactive enough |
| **Procedural SVG + JS** | ✅ you code it (springs, atan2 gaze) | **none** | fastest to "alive", zero art dependency |

## Decision

1. **Ship a procedural SVG + JS rig now** (`overlay/overlay.html`). It depends on zero
   commissioned art, runs offline, and already delivers the full behaviour set:
   3-layer animation (idle base / reactive spring-chain / additive events), spring-damper
   secondary motion, 1:2 inhale:exhale breathing, blink (70/20/150ms, gaze-coupled),
   eyes-lead-head gaze with VOR counter-rotation, blended expressions, additive arm gestures.
2. **Keep the renderer behind the `window.uncle` JS API** (`setState · say · emote ·
   gesture · lookAt`). That object is the only seam between Python and pixels.
3. **Reserve Rive as the upgrade** when commissioned art exists. Swapping in a rigged
   `.riv` re-implements only the `window.uncle` methods against the Rive state-machine
   inputs — the Python bridge (`OverlayController`, gaze feed, event→state mapping) is
   unchanged. Live2D stays a further option if a VTuber-grade ceiling is ever wanted.

## Consequences

- **+** Genuinely alive presence today, no art bottleneck, fully testable in CI/Playwright.
- **+** The art-upgrade path is a contained renderer swap, not a rewrite.
- **−** The procedural rig's visual ceiling is its hand-coded geometry; polish beyond a
  stylised bust needs the Rive (or Live2D) path.
- The Python side must never reach past `window.uncle` into SVG internals, or the seam
  rots and the swap stops being cheap.
