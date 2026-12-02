"""Demo Stage: Multi-cam cuts + Snap Zoom + Impact Shake + Rim Lighting.

Run via AnimForge N-Panel -> Stage (Camera & Light) -> Apply Stage.
Press Numpad 0 in Blender to view through the active camera, then hit Space!
"""


def build_stage(stage):
    # Switch between "kotte_clean" and "gibbson_rim" anytime!
    stage.lighting(
        preset="gibbson_rim",
        rim_color=(0.15, 0.65, 1.0),
    )

    # Shot 1 (Frames 1..25): Establishing wide shot with Kotte-style snap zoom at frame 20
    (
        stage.camera(
            "Wide_Setup",
            frame_start=1,
            lens=35.0,
            offset=(0.6, -4.2, 1.4),
            target_offset=(0.0, 0.0, 1.15),
            dof_fstop=2.8,
        )
        .snap_zoom(frame=20, to_lens=62.0, frames=3)
    )

    # Shot 2 (Frames 26..72): Hero close-up with impact camera shake at frames 28..40
    (
        stage.camera(
            "Hero_Close",
            frame_start=26,
            lens=75.0,
            offset=(-0.8, -2.4, 1.35),
            target_offset=(0.0, 0.0, 1.3),
            dof_fstop=2.0,
        )
        .shake(start=28, end=40, amp=0.07, freq=2, decay=True, seed=42)
    )
