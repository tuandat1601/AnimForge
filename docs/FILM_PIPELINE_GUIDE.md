# AnimForge — Film Pipeline Guide (Camera, Lighting, Environment & Material)

Tài liệu phân tích **cách quay dựng, ánh sáng, bối cảnh và vật liệu** của 2 kênh **Kotte Animation** và **GibbsonTV**, đồng thời định nghĩa **khung tùy chọn (Optional Modules)** để AnimForge có thể mở rộng từ công cụ Animation sang **Solo Filmmaking Toolkit** trong Blender 5.1+.

---

## 1. Đánh giá độ khả thi khi tự động hóa bằng Code + AI

| Mảng | Khả thi bằng Code | Vai trò của AnimForge | Vai trò của Người (User) |
|---|---|---|---|
| **1. Camera & Cắt cảnh** | **Rất cao (95%)** | Tự tạo cam, Track To nhân vật, snap zoom, camera shake, dolly, đổi góc máy theo frame (Timeline Markers) | Chọn góc thích hợp, tinh chỉnh nhẹ nếu cần |
| **2. Lighting (Ánh sáng)** | **Cao (85%)** | Tự dựng Rig đèn theo vị trí nhân vật (Key/Fill/Rim màu), bật DoF & Color Management (`AgX`) | Tinh chỉnh cường độ / màu theo cảm giác mắt |
| **3. Environment (Bối cảnh)** | **Trung bình (50%)** | Dựng nhanh World/Sky, Fog (Volumetric mỏng), sàn/phông nền, đặt ánh sáng môi trường | Tự model hoặc thả asset bối cảnh chính |
| **4. Material (Vật liệu)** | **Note làm sau (40%)** | Preset shader cơ bản (Stylized Plastic, Matte Clay, Rim/Outline), chỉnh roughness hàng loạt | Tự vẽ texture / lookdev chi tiết |

---

## 2. Phân tích Camera & Cách quay dựng

### A. Kotte Animation (`style="kotte"` — Camera phục vụ nhịp hài)
- **Deadpan Static Wide (Góc rộng tĩnh)**: Đặt cam cố định góc rộng/trung, tiêu cự `35mm – 50mm`, để nhân vật làm trò điên rồ trong khung hình tĩnh -> tạo cảm giác hài khô (*deadpan*).
- **Crash / Snap Zoom (Zoom giật thẳng vào mặt)**: Khi nhân vật giật mình hoặc nói câu gây sốc, nhảy tiêu cự từ `35mm -> 85mm` (hoặc cắt thẳng sang Close-up) trong **1–2 frame**!
- **Dutch Tilt (Nghiêng cam)**: Nghiêng trục roll `8° – 18°` khi nhân vật bắt đầu mất bình tĩnh / tình huống vô lý.
- **Chaos Shake**: Rung cam tần số cao (1–2 frame) kèm góc cận mặt lúc la hét, nấu ăn loạn xạ, nổ tung.
- **Cut cứng (Hard Cut)**: Chuyển góc máy liên tục theo nhịp thoại/hiệu ứng âm thanh, ít khi lia máy chậm.

### B. GibbsonTV (`style="gibbson"` — Camera điện ảnh & hành động)
- **Dynamic Low-Angle / Hero Shot**: Đặt cam thấp hơi ngước lên (`28mm – 35mm`) để nhân vật trông ngầu, có uy lực.
- **Smooth Dolly / Push-in**: Tiến cam chậm rãi vào nhân vật ở cảnh căng thẳng trước khi giao tranh.
- **Handheld Micro-Shake**: Lắc cam rất nhẹ và chậm (tần số thấp) xuyên suốt cảnh hành động để tạo cảm giác sống động như phim thật, không bị "chết cứng" kiểu 3D nghiệp dư.
- **Impact Shake + Hitstop**: Rung mạnh ngắn **3–5 frame** ngay khoảnh khắc đấm/va chạm, sau đó tắt dần nhanh.
- **Depth of Field (Xóa phông)**: Tiêu cự dài hơn ở cảnh cận (`65mm – 85mm`, `f/2.0 – f/2.8`) khóa nét vào nhân vật chính để tách khỏi nền.

---

## 3. Phân tích Lighting (Ánh sáng)

### A. Kotte Animation — "Clean Lighting vs Ugly Chaos"
- **Bí quyết**: Nhân vật càng bựa/lố thì ánh sáng càng phải **sạch, sáng rõ, dễ đọc biểu cảm** (chính sự tương phản này làm video buồn cười hơn và trông chuyên nghiệp hơn shitpost thô).
- **Setup chuẩn**:
  - **Key Light (Area/Sun)**: Ánh sáng ấm nhẹ hoặc trắng sạch, góc 45°, tạo bóng đổ rõ ràng nhưng không quá tối gắt.
  - **Fill Light**: Mềm, sáng vừa đủ để không bị tối mặt nhân vật.
  - **Back/Rim Light**: Nhẹ, trắng hoặc hơi lạnh để tách nhân vật khỏi nền.
  - **Render**: Thường ưu tiên **EEVEE** (hoặc Cycles ít sample) để render cực nhanh cho nhịp sản xuất YouTube.

### B. GibbsonTV — "High-Contrast Cinematic Rim Lighting"
- **Bí quyết**: Dùng **đèn viền (Rim Light) có màu tương phản mạnh** (Xanh dương/Cyan vs Cam/Đỏ/Tím) kết hợp nền tối hơn nhân vật để nhân vật "bật" hẳn ra khỏi màn hình (rất ăn ảnh cho thumbnail & phim hành động).
- **Setup chuẩn**:
  - **World / Ambient**: Tối (strength `0.1 – 0.3`) để kiểm soát hoàn toàn bằng đèn chủ động.
  - **Key Light**: Hơi chếch bên/trên, tạo mảng sáng–tối rõ trên mặt và thân.
  - **Strong Colored Rim Light**: Đặt chếch sau lưng nhân vật, cường độ cao, màu nổi (Cyan `#00B4FF`, Tím `#A855F7`, hoặc Đỏ/Cam `#FF5500`).
  - **Atmosphere**: Sương mù mỏng (`Principled Volume` density rất thấp `0.005 – 0.02`) để tia đèn có chiều sâu.
  - **Render**: **Cycles** (hoặc EEVEE Next với Raytracing bật) + Compositor thêm chút **Glare (Fog Glow)** nhẹ.

---

## 4. Environment & Material (Ghi chú nghiên cứu sau)

### Environment (Dựng bối cảnh tối giản)
- Không cần chi tiết rườm rà ở hậu cảnh — cả Kotte lẫn Gibbson đều giữ nền **đơn giản, sạch, ít rác thị giác** để mắt khán giả tập trung 100% vào nhân vật.
- Quy tắc **3 lớp chiều sâu**: Tiền cảnh (mờ nhẹ) -> Nhân vật chính (nét, sáng nhất) -> Hậu cảnh (tối hơn hoặc có sương mù/xóa phông).

### Material (Note để làm sau)
- **Tránh bề mặt nhựa bóng đồng đều**: Chỉ cần khác biệt **Roughness** giữa da/vải (nhám `0.65 – 0.85`), mắt/kim loại/đồ ướt (bóng `0.05 – 0.25`) là model đã lên đời ngay lập tức.
- **Mắt nhân vật**: Luôn để độ bóng cao (`Roughness ~ 0.05`) để bắt ánh sáng đèn (*catchlight*) -> nhân vật nhìn có hồn hơn hẳn.
- **Màu sắc**: Giữ bảng màu gọn (2–3 màu chủ đạo cho nhân vật, nền giảm độ bão hòa *saturation* xuống 20–30%).

---

## 5. Khung kiến trúc mở rộng tùy chọn (Optional Stage Modules)

Khi nào cần làm phim trong Blender, AnimForge sẽ mở rộng theo dạng **module độc lập** (bật/tắt tùy ý, không làm nặng phần animation cốt lõi):

```text
addon/
├── core/
│   ├── ir.py              # AnimClip (đã có)
│   ├── dsl.py             # Rig DSL (đã có)
│   ├── styles.py          # (v0.2) Style presets: kotte, gibbson
│   └── stage_ir.py        # (v0.3+) CameraShot, LightRig, WorldMood (pure Python)
├── blender_adapter.py     # Adapter xương & Action 5.1 (đã có)
└── stage_adapter.py       # (v0.3+) Adapter dựng Camera, Marker Cut, Light Rig, World/Fog
```

### Ví dụ DSL khi mở rộng làm phim (mục tiêu v0.3+)
```python
def build_scene(stage):
    # 1. Chọn bộ đèn theo style & tự bám quanh nhân vật
    stage.lighting(preset="gibbson_rim", target="metarig.004", rim_color=(0.1, 0.6, 1.0))

    # 2. Dựng góc máy + tự cắt cảnh theo frame
    stage.camera("Cam_Wide", frame_start=1, lens=35, target="spine.003", offset=(0, -5, 1.6))
    stage.camera("Cam_Shock", frame_start=24, lens=85, target="spine.006", offset=(0.4, -2.2, 1.8), shake=0.04)
```

> **Nguyên tắc giữ gọn**: Phần Animation (`rig`) và phần Quay dựng (`stage`) luôn tách rời nhau. Khi làm game (xuất sang Godot), chỉ chạy `rig`. Khi làm phim/video YouTube trong Blender, mới bật thêm `stage` (Camera + Lighting).
