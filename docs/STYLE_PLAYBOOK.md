# AnimForge — Animation Style Playbook (AI Knowledge Base)

Tài liệu này phân tích 2 phong cách animation tham chiếu (**Kotte Animation** và **GibbsonTV**) và chuyển hóa chúng thành **quy tắc kỹ thuật & tham số DSL** để AI (Antigravity) đọc và tạo animation đúng "chất" theo lựa chọn của người dùng.

---

## 1. So sánh nhanh 2 phong cách

| Yếu tố | Kotte Animation (`style="kotte"`) | GibbsonTV (`style="gibbson"`) |
|---|---|---|
| **Bản chất** | Snappy Comedy / Hài bựa đột ngột ("eye-pleasing ugliness") | Cinematic Stylized Action / Kể chuyện điện ảnh |
| **Nhịp (Timing)** | **Mượt dẻo + Tương phản gắt**: Vòng chạy/hành động nhanh mượt (`12–16f` @ 24fps), chuyển pose vọt nhanh `2–4f` rồi thắng phanh **đứng hình (Hold)** ở điểm chốt hài | Có nhịp thở: **Slow → Fast → Slow**, xen kẽ hitstop/slow-mo ở điểm cao trào |
| **Nội suy (Easing)** | **Nền `BEZIER` mượt dẻo kiểu cao su (rubber-hose)** với đường cong vọt nhanh + overshoot nảy; chỉ dùng `CONSTANT` cho điểm chốt đứng hình (tuyệt đối không nhét `CONSTANT` vào giữa vòng chạy) | Ưu tiên `BEZIER` (ease-in / ease-out rõ), có gia tốc & trọng lượng |
| **Biến dạng Rig** | **Cố tình phá giải phẫu kiểu 2D cartoon**: extreme squash & stretch (non-uniform `scale`), smear kéo giãn, phóng to đầu/tay/mắt đột ngột | Giữ tỷ lệ giải phẫu hợp lý, tập trung vào đường nét silhouette đẹp |
| **Chuyển động phụ** | **Độ văng đàn hồi + Overlap lố** (đầu/tay văng trễ nhịp), kèm **Panic Shake** khi la hét/hoảng loạn | **Overlap & Follow-through** (đầu, tay, cẳng tay trễ 2–4 frame sau thân) |
| **Điểm ăn tiền** | **Độ mượt dẻo + Độ lố biên độ** và **tương phản bất ngờ** (đang quẫy mượt mà bỗng thắng phanh mặt đơ) | **Trọng lượng (Weight)**, **Lấy đà (Anticipation)** & **Lố đà (Overshoot)** |

---

## 2. Phân tích sâu: Kotte Animation (`style="kotte"`)

### Đặc trưng nhận diện (tham chiếu *How to cook Ratatouille*, *Monster Hunter: this is wild*)
- **Rubber-Hose Fluidity ("Eye-Pleasing Ugliness")**: Chuyển động của Kotte **KHÔNG bị cứng đơ hay giật 5fps** — ngược lại rất **mượt, dẻo và giàu năng lượng** như hoạt hình 2D cao su. Độ hài đến từ **biên độ quá đà** và **biến dạng giải phẫu**, không phải từ việc cắt frame cho giật.
- **Snappy Contrast (Tương phản nhịp)**:
  - Khi **chạy / di chuyển / quẫy**: Dùng `BEZIER` liên tục tốc độ cao (**12–16 frame/vòng chạy 2 bước** ở 24fps = `0.5–0.67s`), đủ 4 pha (`Contact → Down/Squash → Push → Air/Stretch`) với biên độ gấp `1.4x–2.0x` bình thường.
  - Khi **phản ứng / chốt mảng miếng hài**: Vọt sang pose lố trong **2–3 frame** rồi thắng phanh **Deadpan Hold** (đứng hình mặt lạnh 12–24 frame) để khán giả kịp "ngấm" biểu cảm.
- **Extreme Squash & Stretch + Scale Pop**: Ép dẹt thân (`scale=(1.12, 0.88, 1.12)`) khi chạm đất/lấy đà, kéo giãn (`scale=(0.92, 1.12, 0.92)`) khi bật nhảy, và phóng to đầu/bàn tay lên `1.15x–1.5x` ở khoảnh khắc cao trào.
- **Chaos Shake (dùng có chọn lọc)**: Chỉ dùng khi nhân vật la hét, nổ tung hoặc cuống cuồng cực độ — không dùng làm nền cho vòng chạy bình thường.

### Công thức cho AI khi viết clip `kotte`
1. **Vòng lặp hành động (chạy/đi/quẫy)**: **100% `BEZIER` liên tục**, tốc độ nhanh (`12–16f`/vòng), đóng vòng ở `end_frame + 1` để loop không khựng. Tuyệt đối **không** đặt `hold()` (`CONSTANT`) giữa vòng chạy.
2. **Phản ứng & chốt hài**: `snap` trong `2–4 frames` + `hold(bone, f1, f2)` ở điểm chốt.
3. **Squash & Stretch**: Luôn kết hợp non-uniform `scale` trên `spine.003` (thân) và `spine.006` (đầu) theo nhịp nén/giãn.
4. **Exaggeration multiplier**: `1.4x – 2.0x` góc xoay bình thường; vẫn giữ overlap nhẹ cho đầu và cổ tay để chuyển động có độ dẻo cao su.

---

## 3. Phân tích sâu: GibbsonTV (`style="gibbson"`)

### Đặc trưng nhận diện
- **Strong Silhouette Poses**: Mỗi hành động (đấm, né, chạy, giật mình) đều có tư thế chủ đạo (Key Pose) rõ ràng, dễ đọc ngay cả khi chỉ nhìn bóng đen.
- **3 Pha chuẩn mực cho mọi động tác lớn**:
  1. **Anticipation (Lấy đà)**: Ngược hướng hành động chính (4–8 frame). Ví dụ: muốn vung tay ra trước thì kéo vai + tay ra sau trước.
  2. **Action (Ra đòn/Chuyển động)**: Nhanh, dứt khoát (3–6 frame).
  3. **Overshoot & Settle (Lố đà & Hồi về)**: Vượt quá điểm đích 10–15% trong 3–4 frame rồi êm ái trả về vị trí nghỉ (6–10 frame).
- **Overlap & Offset (Độ trễ dây chuyền)**:
  - `spine` (thân) đi trước ở frame `T`.
  - `spine.003` (ngực) trễ `+1–2 frame`.
  - `spine.006` (đầu) & `upper_arm` trễ `+2–3 frame`.
  - `forearm` & `hand` trễ `+3–5 frame`.
- **Hitstop (Khựng lực)**: Ở khoảnh khắc va chạm mạnh, giữ pose gần như đứng yên 2–4 frame kèm rung nhẹ toàn thân để tăng cảm giác lực.

### Công thức cho AI khi viết clip `gibbson`
1. **Transition time**: `6–14 frames` tùy khối lượng xương (thân chậm, tay nhanh).
2. **Interpolation**: Mặc định `BEZIER` với đường cong có gia tốc rõ.
3. **Luôn có Anticipation + Settle**: Mọi cú xoay lớn (`> 25°`) đều phải có key lấy đà ngược chiều nhẹ (`-15%` đến `-25%`) trước đó 4–6 frame.
4. **Luôn có Overlap**: Không đặt keyframe đồng loạt cùng 1 frame cho toàn bộ chuỗi xương; dịch trễ dần từ gốc (`spine`) ra ngọn (`hand`/`head`).

---

## 4. Style Hybrid & Biến thể Kinh dị (`style="kotte_horror"`)

### A. Kotte Horror (`style="kotte_horror"` — Creepy-Goofy / Uncanny Comedy)
Tham chiếu: *Lethal Company*, *R.E.P.O.*, *Content Warning* pha *Kotte Animation*.
- **Bản chất**: Giữ nền chuyển động **dẻo, biên độ lố (`1.25x`)** và **tương phản gắt (`snap` 2f + `hold` đơ)** của `kotte`, nhưng dùng để tạo cảm giác **rợn bất ngờ / mất kiểm soát** thay vì dễ thương.
- **Công thức cho AI**:
  1. **Tư thế bất đối xứng (Asymmetry)**: Vai lệch, đầu nghiêng gãy góc, một tay rũ dài hơn tay kia.
  2. **Idle / Walk**: Nền `BEZIER` lảo đảo, thỉnh thoảng chèn **cú giật cổ/đầu `snap` 2f** rồi **đứng hình `hold`** nhìn chằm chằm.
  3. **Chase / Attack**: Đổ thân cực mạnh về trước, vung tay lố biên độ có `overshoot=0.14`, thêm **scale pop nhẹ (`1.08–1.16x`)** ở đầu/ngực đúng frame cắn/cào để tăng cảm giác giật mình.
  4. **Hit / Panic**: Phản ứng giật ngửa trong 2 frame + `shake` cục bộ tần số cao (`freq=2`).

### B. Style Hybrid (Kết hợp cho nhân vật hoạt hình hài)

Rất hợp cho game indie / phim ngắn hài có cốt truyện:
- **Di chuyển / đi đứng / tương tác bình thường**: Dùng nền **Gibbson** (có trọng lượng, có overlap, nhìn chuyên nghiệp).
- **Khoảnh khắc gây cười / giật mình / phản ứng lố**: Chuyển đột ngột sang **Kotte** (snap 2 frame + hold + shake + scale pop).

---

## 5. Ví dụ cách chọn Style trong AnimForge DSL (mục tiêu v0.2+)

```python
# Ví dụ 1: Kotte Style (hài giật cục)
def build(rig):
    rig.action("Panic_Cook", fps=24, frames=48, style="kotte")
    rig.snap("spine.006", frame=10, rot=(-25, 0, 15), scale=(1.25, 1.25, 1.25))
    rig.hold("spine.006", start=10, end=24)
    rig.shake("spine.006", start=25, end=42, deg=12, freq=2)

# Ví dụ 2: Gibbson Style (hành động có lực & overlap)
def build(rig):
    rig.action("Hero_Turn", fps=24, frames=48, style="gibbson")
    rig.anticipation("spine.002", frame=8, target_rot=(0, 35, 0))
    rig.pose_to_pose("spine.002", start=8, end=20, rot=(0, 35, 0), overshoot=0.15)
    rig.overlap("spine.006", follow="spine.002", delay=3, scale=1.1)
```


---

## 4. Trọng lượng & Quán tính (Weight & Inertia — Libby Pete)

Áp dụng ngay từ bước **Blocking** để đòn đánh và chuyển động có lực, không bị nhẹ bẫng hay nhịp đều (monotone):

1. **Timing & Spacing (Tích lực chậm — Bung lực nhanh):**
   - Dành phần lớn frame ở pha chuẩn bị (*anticipation*) với các keyframe sát nhau (*favored start pose*, nhích 10–15% quãng đường để gồng lực).
   - Chuyển sang tư thế va chạm (*impact/contact*) cực nhanh chỉ trong **3–4 frame**.
2. **Overlap & Drag (Tiêu tán năng lượng):**
   - Không dừng khựng đột ngột ở pose cuối. Cho vũ khí/bàn tay **overshoot + nảy nhẹ (rebound)** sau khi chạm, cơ thể phản ứng trễ 2–4 frame.
3. **Leading Edge (Phân cấp dẫn hướng):**
   - Chọn 1 bộ phận dẫn hướng chính (`pelvis` hoặc `chest`). Ngực xoay trước → vai/cánh tay kéo theo sau → khi ngực dừng lại, tay và vũ khí tiếp tục văng thêm 1 nhịp rồi mới ổn định.
4. **Weight Shifts (Dịch chuyển trọng tâm qua bàn chân):**
   - Tránh khóa cứng 2 chân suốt đòn đánh mạnh. Cho phép bước quá đà (*step overshoot*) rồi thu chân/hạ hông nhẹ ở pha *settle* để lấy lại thăng bằng.

---

## 5. Cổ tay, Bàn tay & Ngón tay (Wrist, Palm & Finger Craft)

1. **Wrist Drag & Follow-through:** Cổ tay không cứng thẳng với cẳng tay — khi tay nâng lên thì cổ tay rủ xuống, khi tay hạ xuống thì cổ tay vểnh nhẹ, dừng trễ hơn cẳng tay **+2 đến +4 frame**.
2. **Palm Orientation:** Luôn chủ đích xoay lòng bàn tay theo ngữ cảnh (múa/dẫn hướng xoay mềm vào trong, đẩy/đỡ hướng ra mục tiêu, thả lỏng hướng vào đùi — tránh để lòng bàn tay úp cứng xuống sàn kiểu T-pose).
3. **Finger Cascade Gradient:** Dùng `rig.hand_pose(side, pose, frame)` (`open`, `relaxed`, `grace`, `point`, `claw`, `fist`) — hệ thống tự động tạo độ cong lệch tự nhiên từ ngón trỏ → út thay vì 4 ngón cong đều như nhựa.
4. **Dynamic Hand State:** Thay đổi trạng thái ngón tay theo pha lực (*anticipation* mở/gồng nhẹ → *impact* siết chặt → *settle* nhả mềm trễ +3f).

---

## 6. Giới hạn khớp toàn thân (Full-Body Anatomical Joint Limits)

- `RigSpace` ([rig_space.py](file:///Users/tuandat/Documents/projects/animforge/addon/core/rig_space.py)) lưu bảng `ANATOMICAL_LIMITS` cho toàn bộ cơ thể (cột sống, cổ, đầu, mắt, miệng/hàm, xương đòn, vai, khuỷu, cổ tay, 3 đốt ngón tay, ngón cái, hông, gối, cổ chân, ngón chân) và xuất kèm vào `rig_profile.json` (`joint_limits`).
- `rig.bend(..., clamp=True)` mặc định tự clamp vào biên độ giải phẫu (`1.0x` cho `neutral`/`gibbson`, `1.35x` cho `kotte`/`kotte_horror`, luôn giữ sàn `0°` chống gập ngược gối/khuỷu/ngón tay).
- `ik_adapter.setup_humanoid_ik()` khóa cả 1-DOF hinge trên `shin`/`forearm` lẫn giới hạn cầu trên `thigh`/`upper_arm` để chặn lỗi vặn ngược đùi/vai 180° (*pole flip*).


---

## 7. Chuẩn Hybrid FK Rotation + IK Điểm Tì (Proportion-Invariant)

- **Mặc định dùng FK Rotation (`rig.bend(...)`) cho chuyển động tự do:** cánh tay không bám đồ (múa, đi, vung, đánh) và chân khi rời đất (đá, *Passé*, *Arabesque*, nhảy). Khi không key `IK_Hand`, adapter tự động đặt `AF_IK = 0.0` cho tay → bất biến 100% với mọi tỷ lệ cơ thể (tay dài, chân dài, cổ dài, chibi), luôn vẽ vòng cung tự nhiên và ăn trực tiếp `ANATOMICAL_LIMITS`.
- **Chỉ bật IK tọa độ (`AF_IK = 1.0`) khi có điểm tì:** khai báo `rig.ground("L"|"R"|"BOTH", start_f, end_f)` cho chân trụ → adapter tự động bật `AF_IK = 1.0` + `AF_GROUND_ROT = 1.0` (lòng bàn chân áp phẳng `Z=0`), và tự nhả về `0.0` (FK thuần) ngay khi chân rời sàn.
- Dùng `rig.shift_weight(frame, to=..., crouch=...)` (tính theo `leg_length` thực tế) để dồn trọng tâm và hạ hông.
