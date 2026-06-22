"""On-screen animated character — a transparent, always-on-top, click-through
window (NSWindow + WKWebView) that renders the persona as a cartoon bust and
swaps animation state per event. Phase 3: the visual half of the companion."""

from .window import run_overlay

__all__ = ["run_overlay"]
