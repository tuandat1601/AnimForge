"""Minimal N-Panel UI, Hot-Reload Timer, and Operators for AnimForge."""

from pathlib import Path
from typing import Optional

import bpy
from bpy.props import BoolProperty, PointerProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup

from . import blender_adapter as adapter
from . import fx_adapter
from . import shot_adapter
from . import stage_adapter

# Lightweight module-level state for Auto Hot-Reload timer
_watch_state = {
    "last_mtime": 0.0,
    "last_path": "",
}


def _default_workspace_dir() -> str:
    candidate = Path(__file__).resolve().parent.parent / "workspace"
    return str(candidate) if candidate.exists() else ""


def _default_clip_file() -> str:
    candidate = Path(__file__).resolve().parent.parent / "workspace" / "clips" / "test_idle.py"
    return str(candidate) if candidate.exists() else ""


def _default_stage_file() -> str:
    candidate = Path(__file__).resolve().parent.parent / "workspace" / "stages" / "demo_stage.py"
    return str(candidate) if candidate.exists() else ""


def _default_fx_file() -> str:
    candidate = Path(__file__).resolve().parent.parent / "workspace" / "fx" / "demo_fx.py"
    return str(candidate) if candidate.exists() else ""


def _default_shot_file() -> str:
    candidate = Path(__file__).resolve().parent.parent / "workspace" / "shots" / "demo_kotte_shot.py"
    return str(candidate) if candidate.exists() else ""


def _hot_reload_timer() -> Optional[float]:
    """Poll clip_file mtime every 0.6s and auto-apply when saved."""
    scene = getattr(bpy.context, "scene", None)
    if scene is None or not hasattr(scene, "animforge"):
        return None

    settings = scene.animforge
    if not settings.auto_reload:
        return None

    clip_path_str = bpy.path.abspath(settings.clip_file).strip()
    if clip_path_str:
        path = Path(clip_path_str)
        if path.exists():
            try:
                mtime = path.stat().st_mtime
            except OSError:
                mtime = 0.0

            if clip_path_str != _watch_state["last_path"]:
                _watch_state["last_path"] = clip_path_str
                _watch_state["last_mtime"] = mtime
            elif mtime > _watch_state["last_mtime"]:
                _watch_state["last_mtime"] = mtime
                armature = adapter.get_active_armature(bpy.context)
                if armature is not None:
                    try:
                        clip = adapter.load_clip_from_file(path)
                        adapter.apply_clip_to_armature(
                            bpy.context,
                            armature,
                            clip,
                            reset_pose=settings.reset_pose,
                        )
                        print(f"[AnimForge] Auto-reloaded '{clip.name}' from {path.name}")
                    except Exception as exc:
                        print(f"[AnimForge] Auto-reload error: {exc}")

    return 0.6


def _on_auto_reload_toggle(self, context) -> None:
    if self.auto_reload:
        clip_path_str = bpy.path.abspath(self.clip_file).strip()
        _watch_state["last_path"] = clip_path_str
        try:
            _watch_state["last_mtime"] = Path(clip_path_str).stat().st_mtime if clip_path_str else 0.0
        except OSError:
            _watch_state["last_mtime"] = 0.0
        if not bpy.app.timers.is_registered(_hot_reload_timer):
            bpy.app.timers.register(_hot_reload_timer, first_interval=0.6)
    else:
        if bpy.app.timers.is_registered(_hot_reload_timer):
            bpy.app.timers.unregister(_hot_reload_timer)


class AnimForgeSettings(PropertyGroup):
    workspace_dir: StringProperty(
        name="Workspace",
        description="Folder where rig_profile.json and clips live",
        subtype="DIR_PATH",
        default=_default_workspace_dir(),
    )
    clip_file: StringProperty(
        name="Clip Script",
        description="Python clip file defining `def build(rig):`",
        subtype="FILE_PATH",
        default=_default_clip_file(),
    )
    reset_pose: BoolProperty(
        name="Reset Pose",
        description="Reset all pose bones to rest before applying clip",
        default=True,
    )
    auto_reload: BoolProperty(
        name="Auto Reload",
        description="Automatically re-apply clip whenever the Clip Script file is saved",
        default=False,
        update=_on_auto_reload_toggle,
    )
    stage_file: StringProperty(
        name="Stage Script",
        description="Optional Python stage file defining `def build_stage(stage):`",
        subtype="FILE_PATH",
        default=_default_stage_file(),
    )
    fx_file: StringProperty(
        name="FX Script",
        description="Optional Python FX file defining `def build_fx(fx):`",
        subtype="FILE_PATH",
        default=_default_fx_file(),
    )
    shot_file: StringProperty(
        name="Shot Script",
        description="Unified Film Mode Shot script defining `def build_shot(shot):`",
        subtype="FILE_PATH",
        default=_default_shot_file(),
    )


class ANIMFORGE_OT_export_rig(Operator):
    bl_idname = "animforge.export_rig"
    bl_label = "Export Rig Profile"
    bl_description = "Export bone names, hierarchy, and rest directions to rig_profile.json"

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        if armature is None:
            self.report({"ERROR"}, "Select an Armature first.")
            return {"CANCELLED"}

        settings = context.scene.animforge
        ws_dir = bpy.path.abspath(settings.workspace_dir).strip()
        if not ws_dir:
            self.report({"ERROR"}, "Set a Workspace folder first.")
            return {"CANCELLED"}

        out_path = Path(ws_dir) / "rig_profile.json"
        try:
            saved = adapter.export_rig_profile(armature, out_path)
        except Exception as exc:
            self.report({"ERROR"}, f"Export failed: {exc}")
            return {"CANCELLED"}

        self.report(
            {"INFO"},
            f"Exported {len(armature.pose.bones)} bones to {saved.name}",
        )
        return {"FINISHED"}


class ANIMFORGE_OT_apply_clip(Operator):
    bl_idname = "animforge.apply_clip"
    bl_label = "Apply Clip"
    bl_description = "Run the selected clip script and apply keyframes to the active Armature"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        if armature is None:
            self.report({"ERROR"}, "Select an Armature first.")
            return {"CANCELLED"}

        settings = context.scene.animforge
        clip_path_str = bpy.path.abspath(settings.clip_file).strip()
        if not clip_path_str:
            self.report({"ERROR"}, "Select a Clip Script (.py) first.")
            return {"CANCELLED"}

        try:
            clip = adapter.load_clip_from_file(Path(clip_path_str))
            applied, missing = adapter.apply_clip_to_armature(
                context,
                armature,
                clip,
                reset_pose=settings.reset_pose,
            )
        except Exception as exc:
            self.report({"ERROR"}, f"Apply failed: {exc}")
            return {"CANCELLED"}

        if missing:
            self.report(
                {"WARNING"},
                f"Applied '{clip.name}' ({len(applied)} bones). Missing: {', '.join(missing[:5])}",
            )
        else:
            self.report(
                {"INFO"},
                f"Applied '{clip.name}' ({len(applied)} bones, {clip.start_frame}-{clip.end_frame})",
            )
        return {"FINISHED"}


class ANIMFORGE_OT_apply_stage(Operator):
    bl_idname = "animforge.apply_stage"
    bl_label = "Apply Stage"
    bl_description = "Build cameras, cuts, and lighting from the selected Stage Script"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.animforge
        stage_path_str = bpy.path.abspath(settings.stage_file).strip()
        if not stage_path_str:
            self.report({"ERROR"}, "Select a Stage Script (.py) first.")
            return {"CANCELLED"}

        target = adapter.get_active_armature(context) or context.active_object
        try:
            spec = stage_adapter.load_stage_from_file(Path(stage_path_str))
            cams, lights = stage_adapter.apply_stage_to_scene(context, spec, target_obj=target)
        except Exception as exc:
            self.report({"ERROR"}, f"Apply Stage failed: {exc}")
            return {"CANCELLED"}

        self.report({"INFO"}, f"Applied Stage ({cams} cam(s), {lights} light(s))")
        return {"FINISHED"}


class ANIMFORGE_OT_clear_stage(Operator):
    bl_idname = "animforge.clear_stage"
    bl_label = "Clear Stage"
    bl_description = "Remove all cameras, lights, and markers created by AnimForge Stage"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        removed = stage_adapter.clear_stage(context)
        self.report({"INFO"}, f"Cleared AnimForge Stage ({removed} object(s) removed)")
        return {"FINISHED"}


class ANIMFORGE_OT_apply_fx(Operator):
    bl_idname = "animforge.apply_fx"
    bl_label = "Apply FX"
    bl_description = "Build stylized VFX and spawned assets from the selected FX Script"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.animforge
        fx_path_str = bpy.path.abspath(settings.fx_file).strip()
        if not fx_path_str:
            self.report({"ERROR"}, "Select an FX Script (.py) first.")
            return {"CANCELLED"}

        ws_dir_str = bpy.path.abspath(settings.workspace_dir).strip()
        ws_dir = Path(ws_dir_str) if ws_dir_str else None
        target = adapter.get_active_armature(context) or context.active_object

        try:
            spec = fx_adapter.load_fx_from_file(Path(fx_path_str))
            count = fx_adapter.apply_fx_to_scene(
                context,
                spec,
                target_obj=target,
                workspace_dir=ws_dir,
            )
        except Exception as exc:
            self.report({"ERROR"}, f"Apply FX failed: {exc}")
            return {"CANCELLED"}

        self.report({"INFO"}, f"Applied FX ({count} object(s) in AnimForge_FX)")
        return {"FINISHED"}


class ANIMFORGE_OT_clear_fx(Operator):
    bl_idname = "animforge.clear_fx"
    bl_label = "Clear FX"
    bl_description = "Remove all VFX objects created by AnimForge FX"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        removed = fx_adapter.clear_fx(context)
        self.report({"INFO"}, f"Cleared AnimForge FX ({removed} object(s) removed)")
        return {"FINISHED"}


class ANIMFORGE_OT_export_scene(Operator):
    bl_idname = "animforge.export_scene"
    bl_label = "Export Scene Profile"
    bl_description = "Export all scene Armatures and Props (coords + bounding boxes) to scene_profile.json"

    def execute(self, context):
        settings = context.scene.animforge
        ws_dir = bpy.path.abspath(settings.workspace_dir).strip()
        if not ws_dir:
            self.report({"ERROR"}, "Set a Workspace folder first.")
            return {"CANCELLED"}

        out_path = Path(ws_dir) / "scene_profile.json"
        try:
            saved, n_arms, n_objs = shot_adapter.export_scene_profile(context, out_path)
        except Exception as exc:
            self.report({"ERROR"}, f"Export Scene failed: {exc}")
            return {"CANCELLED"}

        self.report(
            {"INFO"},
            f"Exported {n_arms} armature(s) & {n_objs} object(s) to {saved.name}",
        )
        return {"FINISHED"}


class ANIMFORGE_OT_apply_shot(Operator):
    bl_idname = "animforge.apply_shot"
    bl_label = "Apply Shot"
    bl_description = "Run the selected Film Shot script (Actors NLA + Locomotion + Props + Stage + FX)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        settings = context.scene.animforge
        shot_path_str = bpy.path.abspath(settings.shot_file).strip()
        if not shot_path_str:
            self.report({"ERROR"}, "Select a Shot Script (.py) first.")
            return {"CANCELLED"}

        ws_dir_str = bpy.path.abspath(settings.workspace_dir).strip()
        ws_dir = Path(ws_dir_str) if ws_dir_str else None

        try:
            spec = shot_adapter.load_shot_from_file(Path(shot_path_str))
            summary = shot_adapter.apply_shot_to_scene(context, spec, workspace_dir=ws_dir)
        except Exception as exc:
            self.report({"ERROR"}, f"Apply Shot failed: {exc}")
            return {"CANCELLED"}

        missing = summary["missing_actors"]
        msg = (
            f"Applied Shot '{spec.name}': "
            f"{len(summary['actors'])} actor(s), {summary['cameras']} cam(s), "
            f"{summary['lights']} light(s), {summary['fx']} fx"
        )
        if missing:
            self.report({"WARNING"}, f"{msg} | Missing: {', '.join(missing)}")
        else:
            self.report({"INFO"}, msg)
        return {"FINISHED"}


class ANIMFORGE_OT_clear_shot(Operator):
    bl_idname = "animforge.clear_shot"
    bl_label = "Clear Shot"
    bl_description = "Remove all AnimForge NLA tracks, prop constraints, Stage, and FX"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        nla, stg, fx = shot_adapter.clear_shot(context)
        self.report(
            {"INFO"},
            f"Cleared Shot ({nla} NLA track(s), {stg} stage, {fx} fx removed)",
        )
        return {"FINISHED"}


class ANIMFORGE_PT_main(Panel):
    bl_label = "AnimForge"
    bl_idname = "ANIMFORGE_PT_main"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AnimForge"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.animforge
        armature = adapter.get_active_armature(context)

        box = layout.box()
        if armature:
            box.label(
                text=f"Rig: {armature.name} ({len(armature.pose.bones)} bones)",
                icon="ARMATURE_DATA",
            )
        else:
            box.label(text="Select an Armature", icon="ERROR")

        layout.prop(settings, "workspace_dir")
        layout.operator("animforge.export_rig", icon="EXPORT")

        layout.separator()

        layout.prop(settings, "clip_file")
        row = layout.row(align=True)
        row.prop(settings, "reset_pose")
        row.prop(settings, "auto_reload")
        layout.operator("animforge.apply_clip", icon="PLAY")


class ANIMFORGE_PT_director(Panel):
    bl_label = "Director (Film Shot)"
    bl_idname = "ANIMFORGE_PT_director"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AnimForge"
    bl_parent_id = "ANIMFORGE_PT_main"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.animforge
        layout.operator("animforge.export_scene", icon="SCENE_DATA")
        layout.prop(settings, "shot_file")
        row = layout.row(align=True)
        row.operator("animforge.apply_shot", icon="SEQUENCE")
        row.operator("animforge.clear_shot", text="", icon="TRASH")


class ANIMFORGE_PT_stage(Panel):
    bl_label = "Stage (Camera & Light)"
    bl_idname = "ANIMFORGE_PT_stage"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AnimForge"
    bl_parent_id = "ANIMFORGE_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        settings = context.scene.animforge
        layout.prop(settings, "stage_file")
        row = layout.row(align=True)
        row.operator("animforge.apply_stage", icon="CAMERA_DATA")
        row.operator("animforge.clear_stage", text="", icon="TRASH")


class ANIMFORGE_PT_fx(Panel):
    bl_label = "FX (Stylized VFX)"
    bl_idname = "ANIMFORGE_PT_fx"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AnimForge"
    bl_parent_id = "ANIMFORGE_PT_main"
    bl_options = {"DEFAULT_CLOSED"}

    def draw(self, context):
        layout = self.layout
        settings = context.scene.animforge
        layout.prop(settings, "fx_file")
        row = layout.row(align=True)
        row.operator("animforge.apply_fx", icon="SHADERFX")
        row.operator("animforge.clear_fx", text="", icon="TRASH")


CLASSES = (
    AnimForgeSettings,
    ANIMFORGE_OT_export_rig,
    ANIMFORGE_OT_apply_clip,
    ANIMFORGE_OT_export_scene,
    ANIMFORGE_OT_apply_shot,
    ANIMFORGE_OT_clear_shot,
    ANIMFORGE_OT_apply_stage,
    ANIMFORGE_OT_clear_stage,
    ANIMFORGE_OT_apply_fx,
    ANIMFORGE_OT_clear_fx,
    ANIMFORGE_PT_main,
    ANIMFORGE_PT_director,
    ANIMFORGE_PT_stage,
    ANIMFORGE_PT_fx,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.animforge = PointerProperty(type=AnimForgeSettings)


def unregister():
    if bpy.app.timers.is_registered(_hot_reload_timer):
        bpy.app.timers.unregister(_hot_reload_timer)
    if hasattr(bpy.types.Scene, "animforge"):
        del bpy.types.Scene.animforge
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
