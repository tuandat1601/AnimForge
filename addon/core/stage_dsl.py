"""Optional Stage DSL for AnimForge (Camera shots, cuts, shake, lighting presets).

Zero bpy dependency. Used by stage scripts defining `def build_stage(stage):`.
"""

from typing import List, Optional, Union

from .stage_ir import (
    CameraShakeSpec,
    CameraShot,
    ColorRGB,
    DollySpec,
    LightRigSpec,
    SnapZoomSpec,
    StageSpec,
    Vec3,
)

VALID_LIGHT_PRESETS = ("kotte_clean", "gibbson_rim")


class CameraBuilder:
    """Fluent handle returned by `stage.camera(...)` for adding shake or snap zoom."""

    def __init__(self, shot: CameraShot) -> None:
        self._shot = shot

    def snap_zoom(self, frame: int, to_lens: float, frames: int = 3) -> "CameraBuilder":
        """Punch focal length to `to_lens` arriving at `frame` over `frames`."""
        self._shot.snap_zooms.append(
            SnapZoomSpec(frame=int(frame), to_lens=float(to_lens), frames=max(1, int(frames)))
        )
        return self

    def shake(
        self,
        start: int,
        end: int,
        amp: float = 0.08,
        freq: int = 2,
        decay: bool = True,
        seed: int = 42,
    ) -> "CameraBuilder":
        """Add camera impact/chaos shake between `start` and `end`."""
        self._shot.shakes.append(
            CameraShakeSpec(
                start=int(start),
                end=int(end),
                amp=float(amp),
                freq=max(1, int(freq)),
                decay=bool(decay),
                seed=int(seed),
            )
        )
        return self

    def dolly(self, start: int, end: int, to_offset: Vec3) -> "CameraBuilder":
        """Smoothly move camera offset to `to_offset` between `start` and `end`."""
        self._shot.dollies.append(
            DollySpec(
                start=int(start),
                end=max(int(start) + 1, int(end)),
                to_offset=to_offset,
            )
        )
        return self


class Stage:
    """Builder passed into stage scripts: `def build_stage(stage): ...`"""

    def __init__(self) -> None:
        self.spec = StageSpec()

    def target(self, object_name: str) -> "Stage":
        """Explicitly set the Blender object name cameras and lights frame around."""
        self.spec.target_name = object_name
        return self

    def lighting(
        self,
        preset: str = "kotte_clean",
        rim_color: ColorRGB = (0.2, 0.6, 1.0),
        world_strength: Optional[float] = None,
        key_energy: Optional[float] = None,
    ) -> "Stage":
        """Configure scene lighting & world mood (`kotte_clean` or `gibbson_rim`)."""
        key = preset.strip().lower()
        if key not in VALID_LIGHT_PRESETS:
            raise ValueError(
                f"Unknown lighting preset '{preset}'. Valid: {', '.join(VALID_LIGHT_PRESETS)}"
            )
        self.spec.lighting = LightRigSpec(
            preset=key,
            rim_color=rim_color,
            world_strength=world_strength,
            key_energy=key_energy,
        )
        return self

    def camera(
        self,
        name: str,
        frame_start: int = 1,
        lens: float = 50.0,
        offset: Vec3 = (0.0, -3.5, 1.4),
        target_offset: Vec3 = (0.0, 0.0, 1.2),
        dof_fstop: Optional[float] = None,
        target: Optional[Union[str, List[str]]] = None,
        bone: Optional[str] = None,
        follow: bool = False,
    ) -> CameraBuilder:
        """Add a camera cut starting at `frame_start`, positioned relative to target (or multi-actor list)."""
        tgt = list(target) if isinstance(target, (list, tuple)) else target
        shot = CameraShot(
            name=name,
            frame_start=int(frame_start),
            lens=float(lens),
            offset=offset,
            target_offset=target_offset,
            dof_fstop=dof_fstop,
            target=tgt,
            bone=bone,
            follow=bool(follow),
        )
        self.spec.cameras.append(shot)
        return CameraBuilder(shot)
