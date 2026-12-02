"""Demo FX: Stylized Action VFX synced to `demo_gibbson.py` (impact at frame 28).

Run via AnimForge N-Panel -> FX (Stylized VFX) -> Apply FX.
All effects are placed inside the `AnimForge_FX` collection and can be wiped
with the trash icon (Clear FX).
"""


def build_fx(fx):
    # 1. Sweeping cyan slash arc right as the right arm swings (frames 25..33)
    fx.slash(
        frame=25,
        at="forearm.R",
        offset=(0.0, -0.15, 0.0),
        rot=(15.0, 0.0, 20.0),
        scale=1.1,
        duration=8,
        color=(0.2, 0.85, 1.0),
        emission=14.0,
    )

    # 2. Punchy comic starburst hit flash on exact impact frame 28
    fx.hit_flash(
        frame=28,
        at="forearm.R",
        offset=(0.0, -0.25, 0.0),
        rot=(90.0, 0.0, 0.0),
        scale=0.8,
        duration=6,
        color=(1.0, 0.92, 0.35),
        emission=20.0,
    )

    # 3. Expanding ground shockwave ring at frame 28
    fx.shockwave(
        frame=28,
        offset=(0.0, 0.0, 0.06),
        scale=1.8,
        duration=14,
        color=(0.25, 0.78, 1.0),
        emission=10.0,
    )

    # 4. Stylized dust puff rising from the ground at frame 29
    fx.puff(
        frame=29,
        offset=(0.35, -0.2, 0.12),
        scale=0.65,
        duration=15,
        color=(0.92, 0.92, 0.96),
        emission=1.4,
    )

    # Optional: spawn your own custom `.blend` VFX asset from `workspace/fx_assets/`
    # fx.spawn("fire_burst.blend", frame=28, at="forearm.R", scale=1.0, duration=20)
