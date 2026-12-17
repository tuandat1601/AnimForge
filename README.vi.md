<div align="center">

# AnimForge

**DSL Diễn hoạt bằng Code & Extension Làm phim AI cho Blender 5.0+**

[![Blender](https://img.shields.io/badge/Blender-5.0%2B-E87D0D?logo=blender&logoColor=white)](https://www.blender.org/)
[![Python](https://img.shields.io/badge/Python-Zero--bpy%20Core-3776AB?logo=python&logoColor=white)](#kiến-trúc)
[![Version](https://img.shields.io/badge/version-0.3.0-blue)](#lộ-trình)
[![License](https://img.shields.io/badge/license-MIT-green)](#giấy-phép)

*Bạn dựng hình, rig và weight nhân vật — để code & AI lo phần animation, đạo diễn camera, ánh sáng và VFX stylized.*

*Thuộc bộ công cụ **Forge Suite** cho Blender 5.0+: [MeshForge](https://github.com/tuandat1601/MeshForge) → [RetopoForge](https://github.com/tuandat1601/RetopoForge) → [TexForge](https://github.com/tuandat1601/TexForge) → **AnimForge**.*

*[English](README.md) • Tiếng Việt*

</div>

---

## Tại sao dùng AnimForge?

Dùng AI viết script `bpy` thuần để diễn hoạt nhân vật 3D thường rất dài dòng, dễ lỗi khi Blender cập nhật và tốn hàng nghìn token.

**AnimForge** giải quyết bằng **Pure-Python DSL không phụ thuộc `bpy`** kết hợp với **1 adapter duy nhất cho Blender 5.0+ Slotted Actions**:
- **Siêu ngắn & dễ đọc**: Viết trọn 1 clip animation hoặc cảnh phim đa camera chỉ trong 20–60 dòng Python sạch — không cần `import bpy`.
- **Preset phong cách dựng sẵn**: Chuyển nhanh giữa **Kotte** (*hài hước rubber-hose, squash & stretch, tương phản giật mạnh*), **Gibbson** (*hành động điện ảnh, anticipation, overshoot & overlap*), hoặc **Neutral**.
- **Hai quy trình chuyên biệt**: Tạo loop tại chỗ cho **Game Engine (Godot/Unity/Unreal)**, hoặc đạo diễn cảnh phim nhiều nhân vật + đa góc máy với **Film Mode**.
- **Bền vững theo phiên bản Blender**: Toàn bộ lời gọi API Blender nằm gọn trong các adapter tách biệt.

---

## Tính năng chính

- **Procedural Animation DSL (`Rig`)** — `key`, `pose`, `snap`, `hold`, `swing`, `shake`, `overlap`, và đổi style giữa clip (`set_style`).
- **Director Mode theo Shot (`Shot`)** — Tự động điều phối 3 lớp NLA cho mỗi nhân vật trong 1 script:
  1. `AF_Base`: vòng lặp nền (`actor.loop(...)`)
  2. `AF_Acting`: diễn xuất liên tục (`with actor.acting() as rig:`)
  3. `AF_Move`: di chuyển trong không gian & tự xoay mặt theo hướng đi (`actor.move(..., face_motion=True)`)
- **Tương tác đạo cụ (`Prop`)** — Gắn/thả đạo cụ theo keyframe `CHILD_OF` (`prop.attach(actor, bone="hand.R", frame=40)`).
- **Sân khấu & Camera động (`Stage`)** — Cắt cảnh đa camera bằng Timeline Marker, bám theo nhân vật (`follow=True`), cận cảnh theo xương (`bone="spine.006"`), `dolly`, `snap_zoom`, `shake`, DoF và preset ánh sáng (`kotte_clean`, `gibbson_rim`).
- **VFX Stylized (`FX`)** — `shockwave`, `hit_flash`, `slash`, `puff` procedural và spawn asset `.blend` ngoài.
- **Xuất hồ sơ Rig & Scene** — 1 click **Export Rig Profile** (`rig_profile.json`) và **Export Scene Profile** (`scene_profile.json`) để AI đọc đủ danh sách xương, tọa độ nhân vật và bounding box đạo cụ.
- **Auto Hot-Reload** — Tự động theo dõi file script và cập nhật ngay vào Blender mỗi khi lưu.

---

## Cài đặt & Sử dụng nhanh

### 1. Clone repo
```bash
git clone https://github.com/tuandat1601/AnimForge.git
cd AnimForge
```

### 2. Liên kết Extension vào Blender 5.0+
**macOS (Blender 5.1):**
```bash
mkdir -p "$HOME/Library/Application Support/Blender/5.1/extensions/user_default"
ln -s "$(pwd)/addon" \
      "$HOME/Library/Application Support/Blender/5.1/extensions/user_default/animforge"
```

### 3. Bật & chạy trong Blender
1. Mở Blender → **Edit → Preferences → Add-ons** → bật **AnimForge**.
2. Mở Sidebar (`N`) → tab **AnimForge**.
3. **Game Clips**: Chọn Armature → bấm **Export Rig Profile** → chọn clip trong `workspace/clips/` → bấm **Apply Clip** → bấm `Space`.
4. **Film Shots**: Bấm **Export Scene Profile** → chọn `workspace/shots/demo_kotte_shot.py` → bấm **Apply Shot** → bấm `Numpad 0` rồi `Space`.

---

## Kiến trúc

```text
AnimForge/
├── addon/                        # Extension độc lập cho Blender 5.0+
│   ├── blender_manifest.toml     # Manifest extension (v0.3.0)
│   ├── ui_panel.py               # Giao diện N-Panel + Auto Hot-Reload
│   ├── blender_adapter.py        # [Adapter] Armature & Slotted Actions
│   ├── shot_adapter.py           # [Adapter] 3-layer NLA, Locomotion & Props
│   ├── stage_adapter.py          # [Adapter] Camera động & Ánh sáng
│   ├── fx_adapter.py             # [Adapter] VFX Stylized
│   └── core/                     # [Pure Python — Zero bpy]
├── workspace/                    # Thư mục làm việc hàng ngày (clips, shots, stages, fx)
└── docs/                         # Tài liệu thiết kế & Playbook phong cách
```

---

## Tài liệu hướng dẫn

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Kiến trúc 3 lớp, quy trình Game & Film, tài liệu DSL.
- [docs/STYLE_PLAYBOOK.md](docs/STYLE_PLAYBOOK.md) — Công thức timing cho phong cách **Kotte Animation** & **GibbsonTV**.
- [docs/FILM_PIPELINE_GUIDE.md](docs/FILM_PIPELINE_GUIDE.md) — Khung hình camera, ánh sáng, chiều sâu bối cảnh và chất liệu stylized.

---

## Lộ trình

- [x] **v0.1** — Core Zero-`bpy`, adapter Blender 5.1 Slotted Actions, `Export Rig Profile`, DSL cơ bản.
- [x] **v0.2** — Style presets (`neutral`, `kotte`, `gibbson`), primitives nâng cao, Auto Hot-Reload, `Stage` & `FX`.
- [x] **v0.3** — **Director Mode (Film Shots)**: 3-layer NLA, prop attach/detach, camera follow/dolly/bone-target.
- [ ] **v0.4** — Semantic Bone Mapping cho cross-rig retargeting, facial/shape-key DSL và hàng đợi render nhiều shot.

---

## Giấy phép

Phân phối theo giấy phép **MIT License**. Xem chi tiết tại [blender_manifest.toml](addon/blender_manifest.toml).
