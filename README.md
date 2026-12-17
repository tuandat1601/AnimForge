<div align="center">

# AnimForge

**Code-driven Animation DSL & AI Filmmaking Extension for Blender 5.0+**

[![Blender](https://img.shields.io/badge/Blender-5.0%2B-E87D0D?logo=blender&logoColor=white)](https://www.blender.org/)
[![Python](https://img.shields.io/badge/Python-Zero--bpy%20Core-3776AB?logo=python&logoColor=white)](#architecture)
[![Version](https://img.shields.io/badge/version-0.3.0-blue)](#roadmap)
[![License](https://img.shields.io/badge/license-MIT-green)](#license)

*Model, rig, and weight your characters — let code & AI handle the animation, camera direction, lighting, and stylized VFX.*

*Part of the **Forge Suite** for Blender 5.0+: [MeshForge](https://github.com/tuandat1601/MeshForge) → [RetopoForge](https://github.com/tuandat1601/RetopoForge) → [TexForge](https://github.com/tuandat1601/TexForge) → **AnimForge**.*

*English • [Tiếng Việt](README.vi.md)*

[Features](#features) • [Quick Start](#quick-start) • [Game Mode vs Film Mode](#two-workflows-game-mode--film-mode) • [Architecture](#architecture) • [Docs](#documentation) • [Roadmap](#roadmap)

</div>

---

## Why AnimForge?

Animating 3D characters with AI usually fails because raw `bpy` scripts are verbose, fragile across Blender updates, and burn thousands of tokens.

**AnimForge** solves this with a **Zero-`bpy` Pure-Python DSL** paired with a **single Blender 5.0+ Slotted Actions adapter**:
- **Low-Token & Human-Readable**: Write an entire animation clip or multi-camera film shot in 20–60 lines of clean Python — no `import bpy` required.
- **Built-in Style Presets**: Switch between **Kotte** (*rubber-hose comedy, squash & stretch, snappy contrast*), **Gibbson** (*cinematic action, anticipation, overshoot & overlap*), or **Neutral**.
- **Two Dedicated Workflows**: Generate clean in-place loops for **Game Engines (Godot/Unity/Unreal)**, or direct multi-actor, multi-camera scenes with **Shot-Based Film Mode**.
- **Future-Proof**: All Blender API calls live in isolated adapters, keeping your clips and shots safe across Blender upgrades.

---

## Features

- **Procedural Animation DSL (`Rig`)** — `key`, `pose`, `snap`, `hold`, `swing`, `shake`, `overlap`, and mid-clip `set_style`.
- **Shot-Based Director Mode (`Shot`)** — Orchestrate 3 automatic animation layers per actor in one script:
  1. `AF_Base` NLA track for repeating cycles (`actor.loop(...)`)
  2. `AF_Acting` NLA track for continuous story performance (`with actor.acting() as rig:`)
  3. `AF_Move` NLA track for world-space locomotion & auto-facing (`actor.move(..., face_motion=True)`)
- **Prop Interaction** — Keyframed `CHILD_OF` attach/detach (`prop.attach(actor, bone="hand.R", frame=40)`).
- **Dynamic Stage (`Stage`)** — Multi-camera Timeline Marker cuts, `follow=True` tracking rigs, bone-targeted close-ups (`bone="spine.006"`), `dolly`, `snap_zoom`, `shake`, DoF, and lighting presets (`kotte_clean`, `gibbson_rim`).
- **Stylized VFX (`FX`)** — Procedural `shockwave`, `hit_flash`, `slash`, `puff`, plus external `.blend` asset spawning.
- **Scene & Rig Introspection** — One-click **Export Rig Profile** (`rig_profile.json`) and **Export Scene Profile** (`scene_profile.json`) so AI agents see every bone, rest direction, actor coordinate, and prop bounding box.
- **Live Iteration** — Built-in **Auto Hot-Reload** watches your script file and updates Blender automatically on save.

---

## Two Workflows: Game Mode & Film Mode

### 1. Game Mode — In-Place Clips (`workspace/clips/*.py`)
Ideal for reusable loops (`Idle`, `Run`, `Attack`) exported via `.glb`/`.fbx` to Godot, Unity, or Unreal.

```python
def build(rig):
    rig.action("Hero_PowerStrike", fps=24, frames=48, style="gibbson")
    rig.key("spine.003", 1, rot=(6, 0, -6))
    rig.pose("spine.003", 24, rot=(18, 0, 22), transition=10)       # auto anticipation + overshoot
    rig.shake("spine.003", 26, 36, deg=6.0, freq=2, decay=True)     # impact recoil
    rig.overlap("spine.006", follow="spine.003", delay=3, scale=0.8)
```

### 2. Film Mode — Unified Shots (`workspace/shots/*.py`)
Ideal for 3–10 second animated shorts combining repeating cycles, continuous acting, world locomotion, dynamic cameras, lighting, and VFX in **one button (`Apply Shot`)**.

```python
def build_shot(shot):
    shot.config(name="Shot01_PanicRun", fps=24, frames=120, style="kotte")

    hero = shot.actor("metarig.004")
    hero.loop("kotte_run", start=1, end=56, blend_out=6)            # Layer 1: NLA base cycle
    hero.place(loc=(-3.0, 0.0, 0.0), rot_z=90.0)
    hero.move(start=1, end=56, to=(1.5, 0.0, 0.0), face_motion=True) # Layer 3: world locomotion
    hero.turn(start=57, end=63, to_deg=0.0)

    with hero.acting() as rig:                                      # Layer 2: continuous acting
        rig.snap("spine.006", 24, rot=(-12, 0, -55), scale=(1.18, 1.18, 1.18), frames=3)
        rig.hold("spine.006", 68, 96, rot=(-8, 0, 14), scale=(1.25, 1.25, 1.25))

    shot.lighting(preset="kotte_clean", target="metarig.004")
    shot.camera("Cam_Track", frame_start=1, lens=35, offset=(0.5, -4.5, 1.4),
                target="metarig.004", follow=True).dolly(1, 56, to_offset=(0.0, -3.2, 1.3))
    shot.camera("Cam_Face", frame_start=64, lens=65, offset=(0.25, -2.0, 1.45),
                target="metarig.004", bone="spine.006", follow=True).snap_zoom(70, 105, frames=2)
    shot.fx.puff(frame=58, at="foot.L", scale=0.75)
```

---

## Quick Start

### 1. Clone the repository
```bash
git clone https://github.com/tuandat1601/AnimForge.git
cd AnimForge
```

### 2. Link the Extension into Blender 5.0+

**macOS (Blender 5.1):**
```bash
mkdir -p "$HOME/Library/Application Support/Blender/5.1/extensions/user_default"
ln -s "$(pwd)/addon" \
      "$HOME/Library/Application Support/Blender/5.1/extensions/user_default/animforge"
```

**Linux (Blender 5.1):**
```bash
mkdir -p "$HOME/.config/blender/5.1/extensions/user_default"
ln -s "$(pwd)/addon" \
      "$HOME/.config/blender/5.1/extensions/user_default/animforge"
```

**Windows (PowerShell — run as Admin or with Developer Mode enabled):**
```powershell
New-Item -ItemType Directory -Force "$env:APPDATA\Blender Foundation\Blender\5.1\extensions\user_default"
New-Item -ItemType SymbolicLink -Path "$env:APPDATA\Blender Foundation\Blender\5.1\extensions\user_default\animforge" -Target "$PWD\addon"
```

### 3. Enable & Run in Blender
1. Open Blender → **Edit → Preferences → Add-ons** → enable **AnimForge**.
2. Open the 3D Viewport sidebar (`N`) → **AnimForge** tab.
3. **For Game Clips**: Select your Armature → click **Export Rig Profile** → choose a clip in `workspace/clips/` → click **Apply Clip** → press `Space`.
4. **For Film Shots**: Click **Export Scene Profile** → choose `workspace/shots/demo_kotte_shot.py` → click **Apply Shot** → press `Numpad 0` then `Space`.

---

## Architecture

```text
AnimForge/
├── addon/                        # Standalone Blender 5.0+ Extension
│   ├── blender_manifest.toml     # Extension manifest (v0.3.0)
│   ├── ui_panel.py               # N-Panel UI + Auto Hot-Reload timer
│   ├── blender_adapter.py        # [Adapter] Armature & Slotted Actions
│   ├── shot_adapter.py           # [Adapter] Scene export, 3-layer NLA, Locomotion & Props
│   ├── stage_adapter.py          # [Adapter] Dynamic Follow/Dolly Cameras & Lighting
│   ├── fx_adapter.py             # [Adapter] Stylized Mesh/Shader VFX & Asset Spawner
│   └── core/                     # [Pure Python — Zero bpy]
│       ├── ir.py / dsl.py        # Clip IR & Rig DSL
│       ├── styles.py             # neutral, kotte, gibbson presets
│       ├── shot_ir.py / shot_dsl.py   # Film Mode Director IR & DSL
│       ├── stage_ir.py / stage_dsl.py # Camera & Lighting IR & DSL
│       └── fx_ir.py / fx_dsl.py       # Stylized VFX IR & DSL
├── workspace/                    # Daily User + AI workspace
│   ├── rig_profile.json          # Exported bone map (with rest_dir)
│   ├── clips/                    # Reusable in-place clip scripts
│   ├── shots/                    # Unified Film Mode shot scripts
│   ├── stages/                   # Standalone Stage scripts
│   └── fx/                       # Standalone FX scripts
└── docs/                         # Detailed design & AI style guides
```

---

## Documentation

> *Note: Detailed design docs are currently written in Vietnamese.*

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — 3-layer architecture, Game & Film workflows, and DSL reference.
- [docs/STYLE_PLAYBOOK.md](docs/STYLE_PLAYBOOK.md) — Deep dive into **Kotte Animation** (Rubber-hose Comedy) & **GibbsonTV** (Cinematic Action) timing formulas for AI.
- [docs/FILM_PIPELINE_GUIDE.md](docs/FILM_PIPELINE_GUIDE.md) — Camera framing, lighting setups, environment depth, and stylized material notes.

---

## Roadmap

- [x] **v0.1** — Zero-`bpy` core, Blender 5.1 Slotted Actions adapter, `Export Rig Profile`, basic DSL (`action`, `key`, `swing`).
- [x] **v0.2** — Style presets (`neutral`, `kotte`, `gibbson`), motion primitives (`pose`, `hold`, `snap`, `shake`, `overlap`), Auto Hot-Reload, optional `Stage` & `FX` modules.
- [x] **v0.3** — **Director Mode (Film Shots)**: `Export Scene Profile`, 3-layer NLA (`AF_Base` + `AF_Acting` + `AF_Move`), prop attach/detach, dynamic follow/bone-target/dolly cameras, unified `Apply Shot`.
- [ ] **v0.4** — Semantic Bone Mapping (`semantic_role`) for cross-rig clip retargeting, facial/shape-key DSL, and multi-shot batch render queue.

---

## Contributing

Contributions, issues, and feature requests are welcome!
1. Fork the repo and create your branch (`git checkout -b feat/my-feature`).
2. Keep all logic in `addon/core/` strictly **Zero-`bpy`** so it stays unit-testable with plain `python3`.
3. Open a Pull Request describing your changes.

## License

Distributed under the **MIT License**. See [blender_manifest.toml](addon/blender_manifest.toml) for details.
