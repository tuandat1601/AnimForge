# AnimForge

Code-driven animation DSL & Blender 5.1+ Extension for rigged 3D models.

## Documentation
- [ARCHITECTURE.md](docs/ARCHITECTURE.md) — Kiến trúc 3 lớp, quy trình làm việc User + AI, và roadmap.
- [STYLE_PLAYBOOK.md](docs/STYLE_PLAYBOOK.md) — Phân tích phong cách **Kotte Animation** (Snappy Comedy) & **GibbsonTV** (Cinematic Action) và công thức timing cho AI.
- [FILM_PIPELINE_GUIDE.md](docs/FILM_PIPELINE_GUIDE.md) — Phân tích Camera, Lighting, Environment, Material của 2 kênh & khung module mở rộng làm phim (`stage`).

## Quick Dev Install (macOS — Blender 5.1)
```bash
mkdir -p "$HOME/Library/Application Support/Blender/5.1/extensions/user_default"
ln -s "/Users/tuandat/Documents/projects/animforge/addon" \
      "$HOME/Library/Application Support/Blender/5.1/extensions/user_default/animforge"
```
Then enable **AnimForge** in Blender (`Edit -> Preferences -> Add-ons`).
