"""Director / Shot DSL for AnimForge Film Mode.

Zero bpy dependency. Used by shot scripts defining `def build_shot(shot):`.
Combines:
- Layer 1 (Base Cycles): `actor.loop("kotte_run", start=1, end=60)`
- Layer 2 (Continuous Acting): `with actor.acting() as rig: ...`
- Layer 3 (World Locomotion): `actor.move(...)`, `actor.turn(...)`
- Prop Interaction: `prop.attach(...)`, `prop.detach(...)`, `prop.move(...)`
- Stage & FX: `shot.lighting(...)`, `shot.camera(...)`, `shot.fx.<effect>(...)`
"""

from contextlib import contextmanager
from typing import Iterator, Optional

from .dsl import Rig
from .fx_dsl import FX
from .shot_ir import (
    ActorTrackSpec,
    NlaLoopSpec,
    ObjectMoveSpec,
    PropAttachSpec,
    PropDetachSpec,
    PropTrackSpec,
    ShotSpec,
    Vec3,
)
from .stage_dsl import CameraBuilder, Stage
from .stage_ir import ColorRGB


class ActorBuilder:
    """Fluent handle for directing a single Armature actor inside a Shot."""

    def __init__(self, shot_spec: ShotSpec, track: ActorTrackSpec) -> None:
        self._shot = shot_spec
        self._track = track
        self._rig: Optional[Rig] = None

    def place(self, loc: Optional[Vec3] = None, rot_z: Optional[float] = None) -> "ActorBuilder":
        """Set the actor's starting world position and/or Z facing angle (degrees) at frame 1."""
        if loc is not None:
            self._track.start_loc = loc
        if rot_z is not None:
            self._track.start_rot_z = float(rot_z)
        return self

    def loop(
        self,
        clip_name: str,
        start: int,
        end: int,
        speed: float = 1.0,
        blend_in: int = 0,
        blend_out: int = 0,
    ) -> "ActorBuilder":
        """Schedule a repeating in-place clip from `workspace/clips/<clip_name>.py` on `AF_Base`."""
        self._track.loops.append(
            NlaLoopSpec(
                clip_name=clip_name,
                start=int(start),
                end=int(end),
                speed=max(0.05, float(speed)),
                blend_in=max(0, int(blend_in)),
                blend_out=max(0, int(blend_out)),
            )
        )
        return self

    def _ensure_rig(self, style: Optional[str] = None) -> Rig:
        if self._rig is None:
            active_style = style or self._shot.style
            self._rig = Rig(style=active_style)
            frames = self._shot.end_frame - self._shot.start_frame + 1
            self._rig.action(
                name=f"AF_Acting_{self._shot.name}_{self._track.name}",
                fps=self._shot.fps,
                frames=frames,
                start=self._shot.start_frame,
                style=active_style,
            )
            self._track.acting_clip = self._rig.clip
        elif style is not None:
            self._rig.set_style(style)
        return self._rig

    @contextmanager
    def acting(self, style: Optional[str] = None) -> Iterator[Rig]:
        """Yield a `Rig` DSL builder for continuous story acting overlaid on `AF_Acting`."""
        rig = self._ensure_rig(style=style)
        yield rig

    def move(
        self,
        start: int,
        end: int,
        to: Vec3,
        from_loc: Optional[Vec3] = None,
        face_motion: bool = True,
        interp: str = "BEZIER",
    ) -> "ActorBuilder":
        """Move the actor's Armature Object in world space from `start` to `end`."""
        self._track.moves.append(
            ObjectMoveSpec(
                start=int(start),
                end=max(int(start) + 1, int(end)),
                to_loc=to,
                from_loc=from_loc,
                face_motion=bool(face_motion),
                interp=interp.upper(),
            )
        )
        return self

    def turn(
        self,
        start: int,
        end: int,
        to_deg: float,
        interp: str = "BEZIER",
    ) -> "ActorBuilder":
        """Rotate the actor's Armature Object around world Z to `to_deg` degrees."""
        self._track.moves.append(
            ObjectMoveSpec(
                start=int(start),
                end=max(int(start) + 1, int(end)),
                to_rot_z=float(to_deg),
                face_motion=False,
                interp=interp.upper(),
            )
        )
        return self


class PropBuilder:
    """Fluent handle for directing a scene Prop object (attach/detach/move)."""

    def __init__(self, track: PropTrackSpec) -> None:
        self._track = track

    def place(self, loc: Vec3) -> "PropBuilder":
        """Set the prop's starting world position at frame 1."""
        self._track.start_loc = loc
        return self

    def attach(
        self,
        actor: str,
        frame: int,
        bone: Optional[str] = None,
    ) -> "PropBuilder":
        """Attach this prop to an actor (optionally a specific bone) starting at `frame`."""
        self._track.attaches.append(
            PropAttachSpec(frame=int(frame), target_actor=actor, bone=bone)
        )
        return self

    def detach(self, frame: int) -> "PropBuilder":
        """Detach this prop from its parent actor at `frame`."""
        self._track.detaches.append(PropDetachSpec(frame=int(frame)))
        return self

    def move(
        self,
        start: int,
        end: int,
        to: Vec3,
        from_loc: Optional[Vec3] = None,
        to_rot_z: Optional[float] = None,
        interp: str = "BEZIER",
    ) -> "PropBuilder":
        """Move or rotate this prop in world space."""
        self._track.moves.append(
            ObjectMoveSpec(
                start=int(start),
                end=max(int(start) + 1, int(end)),
                to_loc=to,
                from_loc=from_loc,
                to_rot_z=to_rot_z,
                face_motion=False,
                interp=interp.upper(),
            )
        )
        return self


class Shot:
    """Top-level Director builder passed into `def build_shot(shot): ...`"""

    def __init__(self) -> None:
        self.spec = ShotSpec()
        self._stage = Stage()
        self._fx = FX()
        self.spec.stage = self._stage.spec
        self.spec.fx = self._fx.spec
        self._actor_builders: dict[str, ActorBuilder] = {}

    @property
    def fx(self) -> FX:
        """Access the integrated FX builder (`shot.fx.puff(...)`, `shot.fx.shockwave(...)`)."""
        return self._fx

    def config(
        self,
        name: str,
        fps: int = 24,
        frames: int = 120,
        start: int = 1,
        style: str = "neutral",
    ) -> "Shot":
        """Configure shot name, framerate, frame range, and default animation style."""
        self.spec.name = name
        self.spec.fps = int(fps)
        self.spec.start_frame = int(start)
        self.spec.end_frame = int(start + frames - 1)
        self.spec.style = style
        return self

    def actor(self, name: str) -> ActorBuilder:
        """Get or create an `ActorBuilder` for an Armature named `name`."""
        if name not in self._actor_builders:
            track = ActorTrackSpec(name=name)
            self.spec.actors[name] = track
            self._actor_builders[name] = ActorBuilder(self.spec, track)
        return self._actor_builders[name]

    def prop(self, name: str) -> PropBuilder:
        """Get or create a `PropBuilder` for a scene object named `name`."""
        if name not in self.spec.props:
            self.spec.props[name] = PropTrackSpec(name=name)
        return PropBuilder(self.spec.props[name])

    def lighting(
        self,
        preset: str = "kotte_clean",
        rim_color: ColorRGB = (0.2, 0.6, 1.0),
        world_strength: Optional[float] = None,
        key_energy: Optional[float] = None,
        target: Optional[str] = None,
    ) -> "Shot":
        """Configure scene lighting & world mood."""
        if target is not None:
            self._stage.target(target)
        self._stage.lighting(
            preset=preset,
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
        target: Optional[str] = None,
        bone: Optional[str] = None,
        follow: bool = False,
    ) -> CameraBuilder:
        """Add a camera cut to this Shot (supports follow, bone tracking, dolly, shake, snap_zoom)."""
        return self._stage.camera(
            name=name,
            frame_start=frame_start,
            lens=lens,
            offset=offset,
            target_offset=target_offset,
            dof_fstop=dof_fstop,
            target=target,
            bone=bone,
            follow=follow,
        )
