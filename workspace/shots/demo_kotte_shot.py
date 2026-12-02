"""Demo Film Shot (v0.3 Director Mode): Kotte Panic Run -> Skid Stop -> Deadpan Shock.

Demonstrates all 3 animation layers + Dynamic Follow/Cut Cameras + FX in ONE script:
- Layer 1 (Base Cycle): Repeats `kotte_run` on `AF_Base` NLA track (frames 1..56)
- Layer 2 (Continuous Acting): Mid-run glance at camera (frames 24..38), then
  full-body skid-brake & deadpan shock reaction (frames 56..120) on `AF_Acting`
- Layer 3 (World Locomotion): Runs from (-3.0, 0, 0) to (1.5, 0, 0) with auto-facing,
  then spins to face the camera at frame 62
- Dynamic Cameras: Follow tracking shot -> Hard cut to head-tracked close-up + snap zoom
- Integrated FX: Cartoon dust puff on skid-brake!
"""


def build_shot(shot):
    shot.config(name="Demo_Kotte_Shot01", fps=24, frames=120, style="kotte")

    hero = shot.actor("metarig.004")

    # Layer 1: Repeating smooth Kotte run cycle during the sprint (frames 1..56)
    hero.loop("kotte_run", start=1, end=56, speed=1.0, blend_out=6)

    # Layer 3: World-space locomotion (run left -> right, then turn toward camera)
    hero.place(loc=(-3.0, 0.0, 0.0), rot_z=90.0)
    hero.move(start=1, end=56, to=(1.5, 0.0, 0.0), face_motion=True)
    hero.turn(start=57, end=63, to_deg=0.0)

    # Layer 2: Continuous acting overlaid on top of base loop & taking over at frame 56+
    with hero.acting() as rig:
        # Mid-run cheeky head glance at camera (overrides only head bone while legs keep running!)
        rig.key("spine.006", 20, rot=(-30, 0, 0))
        rig.snap("spine.006", 24, rot=(-12, 0, -55), scale=(1.18, 1.18, 1.18), frames=3)
        rig.hold("spine.006", 24, 34)
        rig.snap("spine.006", 38, rot=(-30, 0, 0), scale=(1.05, 1.05, 1.05), frames=3)

        # Skid-brake leaning way back (frame 56 -> 62)
        rig.pose("spine", 62, rot=(-22, 0, 0), loc=(0.0, -0.06, 0.0), transition=6)
        rig.pose("spine.003", 62, rot=(-18, 0, 0), scale=(1.12, 0.88, 1.12), transition=6)
        rig.pose("upper_arm.L", 62, rot=(-40, 0, -10), transition=6)
        rig.pose("upper_arm.R", 62, rot=(-40, 0, 10), transition=6)

        # Pop upright into deadpan shock stare at camera (frame 68 -> 96)
        rig.snap("spine", 68, rot=(0, 0, 0), loc=(0.0, 0.0, 0.0), frames=3)
        rig.snap("spine.003", 68, rot=(4, 0, 0), scale=(0.95, 1.08, 0.95), frames=3)
        rig.snap("spine.006", 68, rot=(-8, 0, 14), scale=(1.25, 1.25, 1.25), frames=2)
        rig.snap("upper_arm.L", 68, rot=(-25, 0, 20), frames=2)
        rig.snap("upper_arm.R", 68, rot=(-25, 0, -20), frames=2)

        # Deadpan comedy hold (frames 68..96)
        rig.hold("spine.006", 68, 96)
        rig.hold("spine.003", 68, 96)

        # Brief panic shake at the end (frames 98..116)
        rig.shake("spine.006", 98, 116, deg=11.0, freq=2, axis="XYZ", seed=7)
        rig.snap("spine.006", 120, rot=(0, 0, 0), scale=(1.0, 1.0, 1.0), frames=3)

    # Clean Kotte lighting
    shot.lighting(preset="kotte_clean", target="metarig.004")

    # Camera 1 (Frames 1..63): Side tracking cam following the running actor + gentle dolly-in
    (
        shot.camera(
            "Cam_Track",
            frame_start=1,
            lens=35.0,
            offset=(0.5, -4.5, 1.4),
            target_offset=(0.0, 0.0, 1.1),
            target="metarig.004",
            follow=True,
        )
        .dolly(start=1, end=56, to_offset=(0.0, -3.2, 1.3))
    )

    # Camera 2 (Frames 64..120): Hard cut to head-tracked close-up + Kotte snap zoom + panic shake
    (
        shot.camera(
            "Cam_Face",
            frame_start=64,
            lens=65.0,
            offset=(0.25, -2.0, 1.45),
            target_offset=(0.0, 0.0, 0.05),
            target="metarig.004",
            bone="spine.006",
            follow=True,
            dof_fstop=2.4,
        )
        .snap_zoom(frame=70, to_lens=105.0, frames=2)
        .shake(start=98, end=116, amp=0.05, freq=2, decay=False, seed=19)
    )

    # Integrated cartoon skid-brake dust puff at frame 58
    shot.fx.puff(frame=58, at="foot.L", scale=0.75, duration=14)
