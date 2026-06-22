# The character — how he's alive

He is a **procedural rig**, not a sprite sheet. Every frame, three independent layers
are stacked and everything reaches its target through springs, so motion lags and
settles like a body does. This is how technical animators fake "a present being"
without keyframing every pose.

```
LAYER 1  idle base   breath (1:2 inhale:exhale) + slow weight-sway + per-part noise.
                     Runs forever. Nothing alive is ever perfectly still.
LAYER 2  reactive    gaze/head targets fed through a parent→child spring chain —
                     eyes lead, head lags, body lags more.
LAYER 3  additive    blinks, expressions, arm gestures laid on TOP as weighted
                     deltas that fade in/out and never clobber the base
                     (so he keeps breathing mid-wave).
```

Behaviours, all driven by measured human numbers:

- **Blink** — 70 ms close / 20 ms hold / 150 ms open (the 2:1 open:close ratio is the
  realism tell), log-normal intervals that shorten when talking, 12% double-blinks, and
  a reflex blink on large gaze jumps.
- **Eyes** — smooth pursuit toward the cursor + restless microsaccades + a snap on big
  jumps, a centre deadzone to kill twitch, clamped pupil travel, and **VOR
  counter-rotation** so the gaze stays locked on the cursor while the head turns.
- **Head** — yaw / pitch / roll springs with comfortable clamps (±~25° yaw); only turns
  once the gaze pushes past the eyes' comfort range; leans into the look; curiosity tilt.
- **Expressions** — each emotion is a *vector* of face params (brow height/angle, lid,
  mouth curve/open, tilt) blended toward, never cut, with left-biased asymmetry.
- **Arms** — additive gesture poses (`wave · point · shrug · think · nod`) calibrated by
  eye, masked to the arms so the idle/breath keep running underneath.

## The seam

`window.uncle` is the only contact point between Python and pixels:

| Call | Effect |
|---|---|
| `setState(idle\|talk\|dance\|proud\|disappointed)` | pick emotion + any auto-gesture |
| `say(text, ms)` | speech bubble + talking mouth (composes over any emotion) |
| `emote(name)` | direct expression override |
| `gesture(name, ms)` | play an arm gesture |
| `lookAt(wx, wy)` | window-space cursor → normalized gaze target |

Python drives it from `overlay/window.py`: a ~20 fps gaze feed polls the global cursor
(the window is click-through, so JS can't see the mouse), and an `OverlayController`
queues `setState/say/gesture` from the worker thread, flushed onto AppKit's main thread.

Run it: `python -m screen_uncle.overlay` (gaze only) or
`python -m screen_uncle.overlay --demo` (reacts to a scripted session end-to-end).

## What it would take to raise the art ceiling

The rig's ceiling is its hand-coded geometry. To go from "stylised bust" to "commissioned
character" without touching the Python pipeline (see ADR 0001), the renderer swaps to
**Rive**:

1. **Art + rig in the Rive editor** (one free app, no Photoshop): draw/import the
   character as vector shapes, add bones + mesh deform, and a state machine.
2. **Expose these inputs** on the state machine so `window.uncle` can map onto them:
   - Numbers: `gazeX`, `gazeY` (−100..100), `headYaw`, `headPitch` — for look-at.
   - Booleans: `isTalking`.
   - Triggers: `wave`, `shrug`, `think`, `point`, `blink`, plus one per emotion
     (`proud`, `disappointed`, `delighted`).
3. **Drop the `.riv`** next to `overlay.html` and rewrite only the `window.uncle` methods
   to set those inputs (`@rive-app/canvas`, `canvas-single` build for offline `file://`).

If a VTuber-grade ceiling is ever wanted, Live2D Cubism is the further upgrade — but it
requires a layered PSD from an artist, which is the dependency Rive avoids.
