"""Minimal N-Panel UI, Hot-Reload Timer, and Operators for AnimForge."""

from pathlib import Path
from typing import Optional

import bpy
from bpy.props import BoolProperty, PointerProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup

from . import blender_adapter as adapter
from . import fx_adapter
from . import ik_adapter
from . import preview_adapter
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


def _default_clips_dir() -> str:
    candidate = Path(__file__).resolve().parent.parent / "workspace" / "clips"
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
                        rig_space = adapter.calibrate_armature_space(armature)
                        clip = adapter.load_clip_from_file(path, rig_space=rig_space)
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
    clips_dir: StringProperty(
        name="Clips Folder",
        description="Folder of clip scripts (.py) to batch-apply onto NLA tracks",
        subtype="DIR_PATH",
        default=_default_clips_dir(),
    )
    glb_export_path: StringProperty(
        name="GLB Output",
        description="Target .glb file path for Game Engine export (Godot/Unity/Unreal)",
        subtype="FILE_PATH",
        default="",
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
            rig_space = adapter.calibrate_armature_space(armature)
            clip = adapter.load_clip_from_file(Path(clip_path_str), rig_space=rig_space)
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


class ANIMFORGE_OT_reload_core(Operator):
    bl_idname = "animforge.reload_core"
    bl_label = "Reload Core"
    bl_description = "Hot-reload AnimForge core DSL & style presets without restarting Blender"

    def execute(self, context):
        try:
            adapter.reload_core_modules()
        except Exception as exc:
            self.report({"ERROR"}, f"Reload failed: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, "Reloaded AnimForge core modules & styles")
        return {"FINISHED"}


class ANIMFORGE_OT_switch_action(Operator):
    bl_idname = "animforge.switch_action"
    bl_label = "Switch Action"
    bl_description = "Activate this Action on the Armature and sync Timeline frame range"
    bl_options = {"REGISTER", "UNDO"}

    action_name: StringProperty(name="Action Name")

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        if armature is None:
            self.report({"ERROR"}, "Select an Armature first.")
            return {"CANCELLED"}
        try:
            s, e = adapter.switch_active_action(context, armature, self.action_name)
        except Exception as exc:
            self.report({"ERROR"}, f"Switch failed: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, f"Active: {self.action_name} ({s}-{e})")
        return {"FINISHED"}


class ANIMFORGE_OT_batch_apply(Operator):
    bl_idname = "animforge.batch_apply"
    bl_label = "Batch Apply -> NLA"
    bl_description = "Apply every .py clip in Clips Folder onto separate Blender 5.1 NLA tracks"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        if armature is None:
            self.report({"ERROR"}, "Select an Armature first.")
            return {"CANCELLED"}

        settings = context.scene.animforge
        folder_str = bpy.path.abspath(settings.clips_dir).strip()
        if not folder_str:
            self.report({"ERROR"}, "Select a Clips Folder first.")
            return {"CANCELLED"}

        try:
            applied, missing_map = adapter.batch_apply_folder_to_nla(
                context,
                armature,
                Path(folder_str),
                reset_pose=settings.reset_pose,
            )
        except Exception as exc:
            self.report({"ERROR"}, f"Batch Apply failed: {exc}")
            return {"CANCELLED"}

        if missing_map:
            self.report(
                {"WARNING"},
                f"Batch applied {len(applied)} clip(s); missing bones in: {', '.join(missing_map.keys())}",
            )
        else:
            self.report({"INFO"}, f"Batch applied {len(applied)} clip(s) to NLA tracks")
        return {"FINISHED"}


class ANIMFORGE_OT_export_glb(Operator):
    bl_idname = "animforge.export_glb"
    bl_label = "Export Game GLB"
    bl_description = "Export .glb with all NLA tracks cleanly unmuted for Godot/Unity/Unreal"

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        if armature is None:
            self.report({"ERROR"}, "Select an Armature first.")
            return {"CANCELLED"}

        settings = context.scene.animforge
        out_str = bpy.path.abspath(settings.glb_export_path).strip()
        if not out_str:
            self.report({"ERROR"}, "Set a GLB Output file path first.")
            return {"CANCELLED"}

        out_path = Path(out_str)
        if out_path.suffix.lower() != ".glb":
            out_path = out_path.with_suffix(".glb")

        try:
            saved = adapter.export_game_glb(context, armature, out_path)
        except Exception as exc:
            self.report({"ERROR"}, f"GLB Export failed: {exc}")
            return {"CANCELLED"}

        n_tracks = len(armature.animation_data.nla_tracks) if armature.animation_data else 0
        self.report({"INFO"}, f"Exported {saved.name} ({n_tracks} NLA clip(s))")
        return {"FINISHED"}


class ANIMFORGE_OT_toggle_frame(Operator):
    bl_idname = "animforge.toggle_frame"
    bl_label = "Toggle Frame Gizmo"
    bl_description = "Show or hide the calibrated Character Space bounding frame & spatial anchors"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        if armature is None:
            self.report({"ERROR"}, "Select an Armature first.")
            return {"CANCELLED"}
        try:
            shown = adapter.toggle_character_frame_gizmo(context, armature)
        except Exception as exc:
            self.report({"ERROR"}, f"Frame gizmo failed: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, "Character Frame Gizmo ON" if shown else "Character Frame Gizmo OFF")
        return {"FINISHED"}


class ANIMFORGE_OT_setup_ik(Operator):
    bl_idname = "animforge.setup_ik"
    bl_label = "Setup IK"
    bl_description = "Attach auto-calibrated 4-limb IK & Pole targets using CharacterFrame"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        if armature is None:
            self.report({"ERROR"}, "Select an Armature first.")
            return {"CANCELLED"}
        try:
            configured = ik_adapter.setup_humanoid_ik(context, armature)
        except Exception as exc:
            self.report({"ERROR"}, f"Setup IK failed: {exc}")
            return {"CANCELLED"}
        if not configured:
            self.report({"WARNING"}, "No humanoid limbs detected for IK.")
            return {"CANCELLED"}
        self.report({"INFO"}, f"IK ready: {', '.join(configured)}")
        return {"FINISHED"}


class ANIMFORGE_OT_render_preview(Operator):
    bl_idname = "animforge.render_preview"
    bl_label = "Render Preview"
    bl_description = "Render a fast 2x2 Workbench contact sheet (4 keyframes or 4 angles) for visual check"
    bl_options = {"REGISTER"}

    mode: StringProperty(name="Mode", default="anim")

    def execute(self, context):
        armature = adapter.get_active_armature(context)
        settings = context.scene.animforge
        ws_str = bpy.path.abspath(settings.workspace_dir).strip()
        ws_dir = Path(ws_str) if ws_str else Path(__file__).resolve().parent.parent / "workspace"

        stem = "preview"
        if armature is not None:
            ad = armature.animation_data
            if ad and ad.action:
                stem = ad.action.name
            else:
                stem = armature.name

        out_path = ws_dir / "_preview" / f"{stem}_{self.mode}.png"
        try:
            info = preview_adapter.render_preview_sheet(
                context,
                out_path=out_path,
                armature_obj=armature,
                mode=self.mode,
            )
        except Exception as exc:
            self.report({"ERROR"}, f"Preview render failed: {exc}")
            return {"CANCELLED"}

        self.report({"INFO"}, f"Preview saved: {Path(info['preview_path']).name}")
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
        hdr = box.row(align=True)
        if armature:
            hdr.label(
                text=f"Rig: {armature.name} ({len(armature.pose.bones)} bones)",
                icon="ARMATURE_DATA",
            )
        else:
            hdr.label(text="Select an Armature", icon="ERROR")
        hdr.operator("animforge.reload_core", text="", icon="FILE_REFRESH")

        layout.prop(settings, "workspace_dir")
        row_rig = layout.row(align=True)
        row_rig.operator("animforge.export_rig", icon="EXPORT")
        row_rig.operator("animforge.toggle_frame", text="Frame", icon="ORIENTATION_LOCAL")
        row_rig.operator("animforge.setup_ik", text="Setup IK", icon="CON_KINEMATIC")

        layout.separator()

        layout.prop(settings, "clip_file")
        row = layout.row(align=True)
        row.prop(settings, "reset_pose")
        row.prop(settings, "auto_reload")
        layout.operator("animforge.apply_clip", icon="PLAY")
        prev_row = layout.row(align=True)
        op_anim = prev_row.operator("animforge.render_preview", text="Preview 4F", icon="RENDER_STILL")
        op_anim.mode = "anim"
        op_turn = prev_row.operator("animforge.render_preview", text="Preview 4-View", icon="VIEW_CAMERA")
        op_turn.mode = "turntable"

        # Quick Action Switcher (1-click preview + auto Timeline sync)
        if armature:
            actions = adapter.list_armature_actions(armature)
            if actions:
                active_name = (
                    armature.animation_data.action.name
                    if (armature.animation_data and armature.animation_data.action)
                    else ""
                )
                act_box = layout.box()
                act_box.label(text=f"Actions ({len(actions)}) — 1-Click Preview:", icon="ACTION")
                grid = act_box.grid_flow(columns=2, even_columns=True, align=True)
                for act_name in actions[:16]:
                    op = grid.operator(
                        "animforge.switch_action",
                        text=act_name,
                        depress=(act_name == active_name),
                    )
                    op.action_name = act_name


class ANIMFORGE_PT_game_export(Panel):
    bl_label = "Game Batch & GLB Export"
    bl_idname = "ANIMFORGE_PT_game_export"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "AnimForge"
    bl_parent_id = "ANIMFORGE_PT_main"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.animforge
        layout.prop(settings, "clips_dir")
        layout.operator("animforge.batch_apply", icon="NLA")
        layout.separator()
        layout.prop(settings, "glb_export_path")
        layout.operator("animforge.export_glb", icon="EXPORT")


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
    ANIMFORGE_OT_toggle_frame,
    ANIMFORGE_OT_setup_ik,
    ANIMFORGE_OT_apply_clip,
    ANIMFORGE_OT_render_preview,
    ANIMFORGE_OT_reload_core,
    ANIMFORGE_OT_switch_action,
    ANIMFORGE_OT_batch_apply,
    ANIMFORGE_OT_export_glb,
    ANIMFORGE_OT_export_scene,
    ANIMFORGE_OT_apply_shot,
    ANIMFORGE_OT_clear_shot,
    ANIMFORGE_OT_apply_stage,
    ANIMFORGE_OT_clear_stage,
    ANIMFORGE_OT_apply_fx,
    ANIMFORGE_OT_clear_fx,
    ANIMFORGE_PT_main,
    ANIMFORGE_PT_game_export,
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
