#!/usr/bin/env python3
"""Headless CLI for AnimForge — fast Workbench contact-sheet preview for AI self-check.

Usage (from any project directory):
    # Apply a clip script onto a .blend rig and render 4-frame preview:
    python3 /Users/tuandat/Documents/projects/animforge/cli.py preview \
        --input zombie_base.blend --clip workspace/clips/test_idle.py \
        --out workspace/_preview/test_idle.png

    # Render a 4-angle turntable of a .glb or .blend model/rig:
    python3 /Users/tuandat/Documents/projects/animforge/cli.py preview \
        --input zombie_base.glb --mode turntable --out workspace/_preview/turntable.png

    # Render 4 frames of an existing action embedded in a .blend or .glb:
    python3 /Users/tuandat/Documents/projects/animforge/cli.py preview \
        --input zombie_base.glb --action idle_shamble --frames 1,10,20,30
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parent


def _find_blender() -> str:
    env_bin = os.environ.get("BLENDER_BIN")
    if env_bin and Path(env_bin).exists():
        return env_bin
    in_path = shutil.which("blender")
    if in_path:
        return in_path
    mac_candidates = [
        "/Applications/Blender.app/Contents/MacOS/Blender",
        "/Applications/Blender 5.1.app/Contents/MacOS/Blender",
        "/Applications/Blender 5.0.app/Contents/MacOS/Blender",
    ]
    for cand in mac_candidates:
        if Path(cand).exists():
            return cand
    raise FileNotFoundError(
        "Blender executable not found. Install Blender or set BLENDER_BIN env var."
    )


def _parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="animforge-cli")
    sub = parser.add_subparsers(dest="command", required=True)

    p_prev = sub.add_parser("preview", help="Render a fast 2x2 Workbench preview sheet")
    p_prev.add_argument(
        "--input", "-i", required=True, help="Path to .blend or .glb/.gltf file"
    )
    p_prev.add_argument(
        "--clip", "-c", default=None, help="Optional AnimForge clip .py script to apply"
    )
    p_prev.add_argument(
        "--action", "-a", default=None, help="Optional existing action name to activate"
    )
    p_prev.add_argument(
        "--armature", default=None, help="Optional target armature name (defaults to primary visible armature)"
    )
    p_prev.add_argument(
        "--out", "-o", default=None, help="Output PNG path (default: workspace/_preview/<stem>.png)"
    )
    p_prev.add_argument(
        "--mode",
        choices=("anim", "turntable"),
        default="anim",
        help="anim = 4 keyframes; turntable = Front/Side/Back/3-4",
    )
    p_prev.add_argument(
        "--frames",
        default=None,
        help="Comma-separated 4 frame numbers, e.g. 1,10,18,30",
    )
    p_prev.add_argument(
        "--angle",
        choices=("three_quarter", "front", "side", "back"),
        default="three_quarter",
        help="Camera angle preset for anim mode",
    )
    p_prev.add_argument(
        "--size", type=int, default=384, help="Tile size in px (sheet is 2x2 tiles)"
    )
    p_prev.add_argument(
        "--in-blender", action="store_true", help=argparse.SUPPRESS
    )
    return parser.parse_args(argv)


def _run_inside_blender(args: argparse.Namespace) -> int:
    import bpy

    # Make `addon` importable as a package
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))

    from addon import blender_adapter as adapter
    from addon import combat_validator
    from addon import preview_adapter

    input_path = Path(args.input).resolve()
    if input_path.suffix.lower() in (".glb", ".gltf"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(input_path))

    armature = None
    if args.armature:
        armature = bpy.data.objects.get(args.armature)
        if armature is None or armature.type != "ARMATURE":
            raise RuntimeError(f"Armature '{args.armature}' not found in {input_path.name}.")
    else:
        armature = preview_adapter.find_primary_armature(bpy.context)

    clip_info = {}
    if args.clip:
        if armature is None:
            raise RuntimeError(f"No Armature found in {input_path.name} to apply clip.")
        bpy.context.view_layer.objects.active = armature
        clip_path = Path(args.clip).resolve()
        space = adapter.calibrate_armature_space(armature)
        clip = adapter.load_clip_from_file(clip_path, rig_space=space)
        applied, missing = adapter.apply_clip_to_armature(
            bpy.context, armature, clip, reset_pose=True
        )
        contact_qa = combat_validator.validate_ground_contacts(
            bpy.context.scene, armature, clip
        )
        clip_info = {
            "clip_name": clip.name,
            "applied_bones": len(applied),
            "missing_bones": missing,
            "frame_range": [clip.start_frame, clip.end_frame],
            "contact_qa": contact_qa,
        }
    elif args.action and armature is not None:
        bpy.context.view_layer.objects.active = armature
        f_start, f_end = adapter.switch_active_action(bpy.context, armature, args.action)
        clip_info = {
            "action_name": args.action,
            "frame_range": [f_start, f_end],
        }

    frames: Optional[List[int]] = None
    if args.frames:
        frames = [int(x.strip()) for x in args.frames.split(",") if x.strip()]

    if args.out:
        out_path = Path(args.out).resolve()
    else:
        stem = Path(args.clip).stem if args.clip else (args.action or input_path.stem)
        out_path = REPO_ROOT / "workspace" / "_preview" / f"{stem}_{args.mode}.png"

    result = preview_adapter.render_preview_sheet(
        bpy.context,
        out_path=out_path,
        armature_obj=armature,
        mode=args.mode,
        frames=frames,
        angle=args.angle,
        tile_size=args.size,
    )
    result.update(clip_info)
    print("AF_PREVIEW_RESULT:" + json.dumps(result, ensure_ascii=False))
    return 0


def _run_host_wrapper(args: argparse.Namespace, raw_argv: List[str]) -> int:
    blender_bin = _find_blender()
    input_path = Path(args.input).resolve()
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        return 2

    cmd = [blender_bin, "--background"]
    if input_path.suffix.lower() == ".blend":
        cmd.append(str(input_path))
    else:
        cmd.append("--factory-startup")

    cmd.extend(["--python", str(Path(__file__).resolve()), "--", *raw_argv, "--in-blender"])

    proc = subprocess.run(cmd, capture_output=True, text=True)
    result_line = None
    for line in proc.stdout.splitlines():
        if line.startswith("AF_PREVIEW_RESULT:"):
            result_line = line[len("AF_PREVIEW_RESULT:") :]

    if proc.returncode != 0 or result_line is None:
        sys.stderr.write(proc.stdout[-2000:] + "\n" + proc.stderr[-2000:] + "\n")
        return proc.returncode or 1

    print(result_line)
    return 0


def main() -> int:
    if "--" in sys.argv:
        idx = sys.argv.index("--")
        argv = sys.argv[idx + 1 :]
    else:
        argv = sys.argv[1:]

    args = _parse_args(argv)
    if args.in_blender:
        return _run_inside_blender(args)
    return _run_host_wrapper(args, argv)


if __name__ == "__main__":
    raise SystemExit(main())
