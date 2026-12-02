"""Optional Stylized VFX & Asset Spawner DSL for AnimForge.

Zero bpy dependency. Used by FX scripts defining `def build_fx(fx):`.
"""

from typing import Optional

from .fx_ir import ColorRGB, FxEvent, FxSpec, Vec3


class FX:
    """Builder passed into FX scripts: `def build_fx(fx): ...`"""

    def __init__(self) -> None:
        self.spec = FxSpec()
        self._counter = 0

    def _next_name(self, prefix: str) -> str:
        self._counter += 1
        return f"AF_FX_{prefix}_{self._counter:02d}"

    def target(self, object_name: str) -> "FX":
        """Explicitly set the Blender Armature/Object used as reference for bone positions."""
        self.spec.target_name = object_name
        return self

    def shockwave(
        self,
        frame: int,
        at: Optional[str] = None,
        offset: Vec3 = (0.0, 0.0, 0.0),
        rot: Vec3 = (0.0, 0.0, 0.0),
        scale: float = 1.4,
        duration: int = 12,
        color: ColorRGB = (0.25, 0.8, 1.0),
        emission: float = 10.0,
    ) -> "FX":
        """Spawn an expanding stylized shockwave ring."""
        self.spec.events.append(
            FxEvent(
                kind="shockwave",
                name=self._next_name("Shockwave"),
                frame=int(frame),
                duration=max(2, int(duration)),
                at_bone=at,
                offset=offset,
                rot=rot,
                scale=float(scale),
                color=color,
                emission=float(emission),
            )
        )
        return self

    def hit_flash(
        self,
        frame: int,
        at: Optional[str] = None,
        offset: Vec3 = (0.0, 0.0, 0.0),
        rot: Vec3 = (90.0, 0.0, 0.0),
        scale: float = 0.75,
        duration: int = 6,
        color: ColorRGB = (1.0, 0.92, 0.35),
        emission: float = 18.0,
    ) -> "FX":
        """Spawn a comic/anime starburst impact flash."""
        self.spec.events.append(
            FxEvent(
                kind="hit_flash",
                name=self._next_name("HitFlash"),
                frame=int(frame),
                duration=max(2, int(duration)),
                at_bone=at,
                offset=offset,
                rot=rot,
                scale=float(scale),
                color=color,
                emission=float(emission),
            )
        )
        return self

    def slash(
        self,
        frame: int,
        at: Optional[str] = None,
        offset: Vec3 = (0.0, 0.0, 0.0),
        rot: Vec3 = (0.0, 0.0, 0.0),
        scale: float = 1.2,
        duration: int = 8,
        color: ColorRGB = (0.2, 0.85, 1.0),
        emission: float = 14.0,
    ) -> "FX":
        """Spawn a sweeping crescent slash arc."""
        self.spec.events.append(
            FxEvent(
                kind="slash",
                name=self._next_name("Slash"),
                frame=int(frame),
                duration=max(2, int(duration)),
                at_bone=at,
                offset=offset,
                rot=rot,
                scale=float(scale),
                color=color,
                emission=float(emission),
            )
        )
        return self

    def puff(
        self,
        frame: int,
        at: Optional[str] = None,
        offset: Vec3 = (0.0, 0.0, 0.0),
        scale: float = 0.6,
        duration: int = 14,
        color: ColorRGB = (0.92, 0.92, 0.95),
        emission: float = 1.2,
    ) -> "FX":
        """Spawn a stylized cartoon smoke/dust puff cluster."""
        self.spec.events.append(
            FxEvent(
                kind="puff",
                name=self._next_name("Puff"),
                frame=int(frame),
                duration=max(2, int(duration)),
                at_bone=at,
                offset=offset,
                rot=(0.0, 0.0, 0.0),
                scale=float(scale),
                color=color,
                emission=float(emission),
            )
        )
        return self

    def spawn(
        self,
        asset_path: str,
        frame: int,
        at: Optional[str] = None,
        offset: Vec3 = (0.0, 0.0, 0.0),
        rot: Vec3 = (0.0, 0.0, 0.0),
        scale: float = 1.0,
        duration: int = 24,
        object_name: Optional[str] = None,
    ) -> "FX":
        """Append object(s) from an external `.blend` VFX asset file and time them."""
        self.spec.events.append(
            FxEvent(
                kind="spawn",
                name=self._next_name("Asset"),
                frame=int(frame),
                duration=max(2, int(duration)),
                at_bone=at,
                offset=offset,
                rot=rot,
                scale=float(scale),
                asset_path=asset_path,
                asset_object=object_name,
            )
        )
        return self
