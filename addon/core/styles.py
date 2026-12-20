"""Style presets for AnimForge animation DSL.

Pure Python data definitions (zero bpy dependency).
Presets encode timing, anticipation, overshoot, and snap behavior inspired by
different animation styles:
- neutral:      Clean, predictable keyframing with no automatic anticipation/overshoot.
- kotte:        Snappy Comedy (1-3 frame snaps, deadpan holds, punchy pops).
- kotte_horror: Creepy-Goofy Horror (Lethal Company / R.E.P.O. — rubbery exaggeration + sudden uncanny snaps & holds).
- gibbson:      Cinematic Stylized Action (anticipation, overshoot, settle, overlap).
"""

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class StylePreset:
    """Parameters that shape how DSL motion primitives generate keyframes."""

    name: str
    interp: str = "BEZIER"
    transition_frames: int = 6
    snap_frames: int = 3
    anticipation: float = 0.0
    overshoot: float = 0.0
    exaggeration: float = 1.0


STYLES: Dict[str, StylePreset] = {
    "neutral": StylePreset(
        name="neutral",
        interp="BEZIER",
        transition_frames=6,
        snap_frames=3,
        anticipation=0.0,
        overshoot=0.0,
        exaggeration=1.0,
    ),
    "kotte": StylePreset(
        name="kotte",
        interp="BEZIER",
        transition_frames=3,
        snap_frames=2,
        anticipation=0.0,
        overshoot=0.08,
        exaggeration=1.15,
    ),
    "kotte_horror": StylePreset(
        name="kotte_horror",
        interp="BEZIER",
        transition_frames=4,
        snap_frames=2,
        anticipation=0.10,
        overshoot=0.14,
        exaggeration=1.25,
    ),
    "gibbson": StylePreset(
        name="gibbson",
        interp="BEZIER",
        transition_frames=8,
        snap_frames=4,
        anticipation=0.22,
        overshoot=0.18,
        exaggeration=1.05,
    ),
}


def get_style(name: str) -> StylePreset:
    """Look up a StylePreset by name (case-insensitive)."""
    key = name.strip().lower()
    if key not in STYLES:
        valid = ", ".join(sorted(STYLES.keys()))
        raise ValueError(f"Unknown style '{name}'. Available styles: {valid}")
    return STYLES[key]
