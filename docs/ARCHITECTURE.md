# AnimForge — System Architecture & Workflow

Tài liệu thiết kế tổng thể của **AnimForge**: công cụ làm animation bằng code + AI cho Blender 5.1+, tối ưu **ít token AI nhất**, **dễ bảo trì khi Blender update**, và **hỗ trợ chọn phong cách animation (Style Presets)**.

---

## 1. Triết lý thiết kế (3 nguyên tắc cốt lõi)

1. **Zero-`bpy` Core**: Toàn bộ logic toán học, DSL, Style Preset và IR (Intermediate Representation) viết bằng Python thuần trong `addon/core/`. AI chỉ cần sinh file clip 15–40 dòng không cần `import`.
2. **Single Adapter Boundary**: Duy nhất `addon/blender_adapter.py` gọi API của Blender (`bpy`, `bpy_extras.anim_utils`, Slotted Actions 5.1). Khi Blender nâng cấp phiên bản mới (5.2, 5.3, 6.0...), chỉ cần sửa đúng 1 file này.
3. **File-Based Workflow (Low Token)**: Blender xuất `rig_profile.json` 1 lần -> AI đọc profile + `STYLE_PLAYBOOK.md` -> AI viết file `workspace/clips/<clip>.py` -> Blender nạp và apply trực tiếp lên Armature.

---

## 2. Kiến trúc 3 lớp

```text
animforge/
├── docs/
│   ├── ARCHITECTURE.md          # Tài liệu kiến trúc, API chuẩn & roadmap (file này)
│   ├── STYLE_PLAYBOOK.md        # Kiến thức phong cách (Kotte vs Gibbson) để AI học
│   └── FILM_PIPELINE_GUIDE.md   # Camera, Lighting, Environment, Material cho làm phim
├── addon/                       # Blender 5.1+ Extension (v0.3.0, tự chạy độc lập)
│   ├── blender_manifest.toml    # Khai báo extension (blender_version_min = "5.0.0")
│   ├── __init__.py              # Entry point register/unregister
│   ├── ui_panel.py              # N-Panel (Anim + 2 mục gập gọn: Stage & FX)
│   ├── blender_adapter.py       # [LỚP 2 - Anim] Duy nhất đụng bpy cho Armature/Slotted Actions 5.1
│   ├── stage_adapter.py         # [LỚP 2 - Stage] Tùy chọn: Camera, Timeline Cuts, Shake, Lighting
│   ├── fx_adapter.py            # [LỚP 2 - FX] Tùy chọn: Stylized Mesh VFX & `.blend` Asset Spawner
│   └── core/                    # [LỚP 1] Pure Python (KHÔNG đụng bpy)
│       ├── ir.py                # AnimClip, BoneTrack, Keyframe
│       ├── styles.py            # Style Presets: neutral, kotte, gibbson
│       ├── dsl.py               # Rig builder API (action, key, hold, snap, pose, shake, overlap, swing)
│       ├── stage_ir.py          # StageSpec, CameraShot, LightRigSpec, Shake/SnapZoom IR
│       ├── stage_dsl.py         # Stage builder API (lighting, camera, snap_zoom, shake)
│       ├── fx_ir.py             # FxEvent, FxSpec
│       └── fx_dsl.py            # FX builder API (shockwave, hit_flash, slash, puff, spawn)
└── workspace/                   # [LỚP 3] Thư mục làm việc hằng ngày của User & AI
    ├── rig_profile.json         # Bản đồ xương (có rest_dir) xuất từ Blender
    ├── clips/                   # File animation script (`def build(rig):`)
    │   ├── test_idle.py
    │   ├── demo_kotte.py
    │   └── demo_gibbson.py
    ├── stages/                  # File stage tùy chọn (`def build_stage(stage):`)
    │   └── demo_stage.py
    ├── fx/                      # File FX tùy chọn (`def build_fx(fx):`)
    │   └── demo_fx.py
    └── fx_assets/               # (Tùy chọn) Thư mục chứa file `.blend` VFX riêng để gọi qua `fx.spawn()`
```

### Luồng dữ liệu (Data Flow)

```text
[Blender Armature]
        │  (Export Rig Profile - 1 lần/model)
        ▼
workspace/rig_profile.json
        │
        ├──► [AI + STYLE_PLAYBOOK.md] ──► viết workspace/clips/<name>.py
        │
        ▼
[addon/core/dsl.py + styles.py] ──► sinh AnimClip (IR thuần Python)
        │
        ▼
[addon/blender_adapter.py] ──► tạo Action + ActionSlot (Blender 5.1) + ghi Keyframes
        │
        ▼
[Blender Timeline / NLA] ──► User preview, tinh chỉnh nếu cần, export .glb / .fbx sang Godot
```

---

## 3. Thiết kế Motion Primitives & Style System (cho v0.2+)

Để người dùng có thể chọn phong cách (**Kotte** / **Gibbson** / **Hybrid**) dễ dàng và AI viết clip cực ngắn:

### A. Style Presets (`core/styles.py`)
Mỗi preset định nghĩa các mặc định cho `Rig`:
- `neutral`: `default_interp="BEZIER"`, `transition_frames=8`, `overshoot=0.0`, `exaggeration=1.0`.
- `kotte`: `default_interp="LINEAR"`, `transition_frames=2`, `overshoot=0.20`, `exaggeration=1.5`, ưu tiên `snap` + `hold` + `shake`.
- `gibbson`: `default_interp="BEZIER"`, `transition_frames=10`, `overshoot=0.12`, `exaggeration=1.0`, tự động thêm `anticipation` + `overlap`.

### B. Bộ lệnh DSL Animation (`def build(rig):` — Đã có ở v0.2)
| Lệnh | Tác dụng | Dùng nhiều ở style |
|---|---|---|
| `rig.action(name, fps=24, frames=48, start=1, style=None)` | Khai báo clip & style mặc định (`neutral` / `kotte` / `gibbson`) | Tất cả |
| `rig.set_style(style)` | Đổi style giữa clip | Hybrid |
| `rig.key(bone, frame, rot, loc, scale, interp)` | Đặt keyframe trực tiếp (độ XYZ) | Tất cả |
| `rig.swing(bone, axis, deg, ...)` | Dao động sin lặp (thở, vung tay, lắc đầu) | Tất cả |
| `rig.hold(bone, start, end, rot, loc, scale)` | Giữ đứng hình tuyệt đối (`CONSTANT` không trôi Bezier) | Kotte, Gibbson |
| `rig.snap(bone, frame, rot, loc, scale, frames)` | Giật nhanh sang pose mới trong 1–3 frame | Kotte |
| `rig.pose(bone, frame, rot, loc, scale, transition, antic, overshoot)` | Chuyển tư thế theo style (tự sinh lấy đà + lố đà + hồi êm) | Gibbson |
| `rig.shake(bone, start, end, deg, freq, axis, seed, decay)` | Rung bần bật (hoảng loạn `decay=False` hoặc va chạm `decay=True`) | Kotte, Gibbson |
| `rig.overlap(bone, follow, delay=3, scale=1.0)` | Tự động trễ nhịp theo xương cha | Gibbson |

### C. Bộ lệnh DSL Stage tùy chọn (`def build_stage(stage):` — Đã có ở v0.2, nâng cấp v0.3)
- `stage.target(object_name)` — chọn object tâm khung hình (mặc định tự lấy Armature đang chọn).
- `stage.lighting(preset="kotte_clean" | "gibbson_rim", rim_color=(r,g,b), world_strength, key_energy)` — dựng bộ 3 đèn + World mood.
- `stage.camera(name, frame_start, lens, offset, target_offset, dof_fstop, target=None, bone=None, follow=False)` — tạo camera có `TRACK_TO`, bám mục tiêu động (`target` + `bone`), bám di chuyển (`follow=True`), DoF và tự gắn Timeline Marker cắt cảnh:
  - `.snap_zoom(frame, to_lens, frames=3)` — giật tiêu cự.
  - `.shake(start, end, amp=0.08, freq=2, decay=True, seed=42)` — rung camera.
  - `.dolly(start, end, to_offset)` — tiến/lùi/lia máy mượt.
- Tất cả object Stage nằm trong collection `AnimForge_Stage`, dọn sạch bằng nút **Clear Stage**.

### D. Film Mode — Director / Shot DSL (`def build_shot(shot):` — v0.3)
Tách biệt hoàn toàn với Game Mode (clip lẻ tại chỗ), **Film Mode** lấy đơn vị là **Shot (3–10 giây)**, điều phối đồng thời nhiều nhân vật, đạo cụ, camera động, đèn và FX trong 1 file `workspace/shots/<shot>.py` duy nhất:
- **Export Scene Profile**: Xuất `workspace/scene_profile.json` chứa toàn bộ Armature (vị trí, hướng, xương + `rest_dir`) và Props/Meshes chính (vị trí, bounding box) để AI "nhìn thấy" cả sân khấu.
- **3 Lớp Animation tự động trên mỗi `actor = shot.actor(name)`**:
  1. `actor.loop(clip_name, start, end, speed=1.0, blend_in=0, blend_out=0)` — đẩy Action lặp lên NLA Track `AF_Base`.
  2. `with actor.acting() as rig:` — viết diễn xuất xuyên suốt bằng DSL `Rig` quen thuộc, tự đẩy lên NLA Track `AF_Acting` đè lên `AF_Base`.
  3. `actor.move(start, end, to=(x,y,z), face_motion=True)` / `actor.turn(start, end, to_deg)` — di chuyển & xoay Object Armature trong không gian 3D.
- **Tương tác Đạo cụ (`prop = shot.prop(name)`)**: `prop.attach(actor, bone, frame)`, `prop.detach(frame)`, `prop.move(...)`.
- **Tích hợp Stage & FX**: `shot.lighting(...)`, `shot.camera(...)`, và `shot.fx` chạy chung trong 1 nút **Apply Shot** (và dọn sạch bằng **Clear Shot**).

### D. Bộ lệnh DSL FX tùy chọn (`def build_fx(fx):` — Đã có ở v0.3)
- `fx.target(object_name)` — chọn Armature/Object làm mốc lấy vị trí xương (mặc định lấy Armature đang chọn).
- `fx.slash(frame, at=bone, offset, rot, scale, duration, color, emission)` — vệt chém hình lưỡi liềm quét ngang.
- `fx.hit_flash(frame, at=bone, offset, rot, scale, duration, color, emission)` — tia sao lóe va chạm kiểu anime/comic.
- `fx.shockwave(frame, at=bone, offset, rot, scale, duration, color, emission)` — vòng sóng xung kích bung ra.
- `fx.puff(frame, at=bone, offset, scale, duration, color, emission)` — cụm khói/bụi hoạt hình bay lên.
- `fx.spawn(asset_path, frame, at=bone, offset, rot, scale, duration, object_name)` — gọi object từ file `.blend` trong `workspace/fx_assets/` vào đúng frame & vị trí xương.
- Tất cả FX nằm gọn trong collection `AnimForge_FX`, dọn sạch bằng nút **Clear FX**.

---

## 4. Quy trình làm Animation hằng ngày (User + AI)

1. **Chuẩn bị model**: Mở model đã rig trong Blender -> chọn đúng Armature đang điều khiển mesh -> bấm **Export Rig Profile**.
2. **Đặt hàng AI**: Mô tả ngắn gọn hành động + chọn phong cách, ví dụ:
   - *"Làm clip tuần lộc giật mình rớt mũ, kiểu **Kotte** 48 frame."*
   - *"Làm clip nhân vật rút kiếm chuẩn bị đánh, kiểu **Gibbson** 60 frame."*
3. **Preview & Tinh chỉnh**: AI ghi file vào `workspace/clips/` -> User bấm **Apply Clip** (hoặc bật Auto-Reload ở v0.2) -> nhấn **Space** xem ngay trong Blender. Nếu góc xoay tay chưa ưng, bảo AI chỉnh trực tiếp thông số.
4. **Xuất sang Game (Godot)**: Khi đã ưng các Action trong Blender, đẩy vào NLA hoặc giữ nguyên các Action -> Export `.glb` sang Godot (không cần code runtime nặng, giữ trọn animation chuẩn).

---

## 5. Lộ trình nâng cấp gọn nhẹ (Roadmap)

- **v0.1 (Đã xong)**: Khung 3 lớp, Blender 5.1 Slotted Actions, `Export Rig Profile`, `Apply Clip`, DSL cơ bản (`action`, `key`, `swing`).
- **v0.2 (Đã xong)**:
  - `core/styles.py` (`neutral`, `kotte`, `gibbson`) + primitives (`hold`, `snap`, `shake`, `pose`, `overlap`).
  - **Reset Pose** + **Auto Hot-Reload** trong UI, xuất thêm `rest_dir` vào `rig_profile.json`.
  - Module tùy chọn **`stage`** (`stage_ir.py`, `stage_dsl.py`, `stage_adapter.py`): Camera + Multi-Cam Cut + Snap Zoom + Shake + DoF + Lighting Presets (`kotte_clean`, `gibbson_rim`) + nút Clear Stage.
- **v0.3 (Đã xong)**:
  - Module tùy chọn **`fx`** (`fx_ir.py`, `fx_dsl.py`, `fx_adapter.py`): Stylized Procedural VFX (`slash`, `hit_flash`, `shockwave`, `puff`) bám đúng vị trí xương ở đúng frame + `.blend` Asset Spawner (`fx.spawn`) + nút **Clear FX**.
- **v0.4 (Kế tiếp — Tái sử dụng & Làm phim)**:
  - Bone Mapping (`semantic_role`) để chạy 1 clip chung cho nhiều rig khác tên xương.
  - Hỗ trợ dựng nhanh World/Fog & Material quick-tweaker.
