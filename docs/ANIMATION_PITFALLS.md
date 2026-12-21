# AnimForge — Sổ tay Lỗi Animation Thường Gặp & Cách Phòng Tránh (Pitfalls & Fixes)

Tài liệu ghi lại toàn bộ các lỗi thực chiến đã gặp khi làm animation bằng code cho rig FK/Rigify trong Blender 5.1+ và xuất sang Godot 4, kèm cách phòng tránh & kiểm tra tự động.

---

## 1. Chân bị lơ lửng & quặc qua lại (FK Spine-to-Leg Coupling)
- **Triệu chứng**: Nhân vật đứng `idle` hoặc vung tay tấn công nhưng 2 chân đung đưa ngang như con lắc và nhấc khỏi mặt sàn.
- **Nguyên nhân**: Trên rig FK (Rigify `metarig`), 2 xương đùi `thigh.L/R` là con trực tiếp của xương gốc `spine`. Mọi góc xoay `rot_x` (cúi) hoặc `rot_z` (nghiêng) đặt trực tiếp lên `spine` sẽ kéo theo cả 2 chân văng trong không trung.
- **Cách phòng tránh (Bắt buộc)**:
  1. Ở mọi clip đứng tại chỗ (`idle`, `attack`, `block`, `stagger`, `claw_gate`), **luôn giữ `spine` `rot = (0, 0, 0)`**.
  2. Dùng lệnh mới **`rig.stance(frame, knee_deg=14, leg_len=0.80)`** — tự động gập gối đối xứng (`thigh=-a`, `shin=+2a`, `foot=-a`) và hạ `spine.loc` đúng bằng `leg_len * (1 - cos(a))` để bàn chân bám chặt mặt sàn.
  3. Đặt toàn bộ động tác gù lưng, lắc lư, vặn mình, ngả người lên **`spine.001`**, **`spine.002`**, **`spine.003`** (nằm phía trên hông nên không ảnh hưởng chân).
  4. Ở clip đi/chạy (`walk`, `run`), chỉ xoay `rot_y` (vặn hông nhẹ) trên `spine`, **không** xoay `rot_x` hay `rot_z` trên `spine`.

---

## 2. Khớp tay/chân bị gập ngược chiều (Sai trục cục bộ Local Axes)
- **Triệu chứng**: Khuỷu tay gập ra sau, tay vung ngược ra lưng thay vì đưa ra trước, hoặc đầu gối gập ngược.
- **Nguyên nhân**: Mỗi rig có hướng trục cục bộ `X, Y, Z` khác nhau (đặc biệt giữa `upper_arm.L` và `upper_arm.R`). Nếu chỉ nhìn `rest_dir` (trục Y) thì không biết `+rot_x` hay `-rot_x` là gập về trước.
- **Cách phòng tránh (Đã nâng cấp ở v0.4)**:
  - Bấm **Export Rig Profile** (v0.4) — `rig_profile.json` giờ xuất đủ **`axes: {x, y, z}`**, **`length`** và **`armature_scale`**.
  - AI/người viết clip kiểm tra quy tắc bàn tay phải trên `axes`:
    - Ví dụ Rigify `metarig`: `X × Y = Z` → biết chắc dấu `+`/`-` của từng khớp trước khi viết keyframe.

---

## 3. Lỗi tính sai độ cao tiếp đất vì `Armature.scale != (1, 1, 1)`
- **Triệu chứng**: Khi làm clip ngã chết (`death`) hoặc hạ hông (`loc` trên `spine`), nhân vật nằm lơ lửng cách sàn 30–50cm hoặc chìm sâu xuống đất.
- **Nguyên nhân**: `pbone.location` tính theo **hệ tọa độ cục bộ của xương (chưa nhân `armature.scale`)**, còn sàn thế giới (World Z = 0) đã nhân `armature.scale`. Ví dụ `zombie_base` có `armature_scale = [2.65, 2.65, 2.65]`, nên 1 đơn vị `loc` dịch chuyển tới `2.65m` ngoài world!
- **Cách phòng tránh**:
  - Đọc `armature_scale` và `length` trong `rig_profile.json` v0.4.
  - Công thức hạ hông khi gập gối vẫn tính bằng `leg_len` cục bộ (`thigh.length + shin.length`), không nhân `armature_scale`.
  - Với clip ngã nằm sàn (`death`), luôn đo kiểm world-space `Z` của `spine.head` và `foot.tail` ở frame cuối trong Blender để chắc chắn nằm sát sàn (`Z > 0` nhẹ, không lơ lửng).

---

## 4. Export `.glb` sang Godot bị thiếu animation hoặc chỉ có 1 clip
- **Triệu chứng**: Trong Blender có đủ 8–9 NLA Track nhưng export `.glb` sang Godot chỉ thấy 1 clip hoặc rỗng.
- **Nguyên nhân**:
  1. Các NLA Track đang bị **mute** (tắt) → glTF exporter mặc định bỏ qua track bị mute.
  2. Còn giữ **Active Action** trên Armature lúc export → xung đột với chế độ `NLA_TRACKS`.
  3. Trên Blender 5.0+, strip NLA không có `ActionSlot` hợp lệ.
- **Cách phòng tránh (Đã tự động hóa ở v0.4)**:
  - Dùng mục **Game Batch & GLB Export** ngay trên N-Panel:
    1. Bấm **Batch Apply -> NLA** để apply cả thư mục clip thành NLA Track có sẵn `ActionSlot`.
    2. Bấm **Export Game GLB** — tự động unmute toàn bộ NLA Track, tạm gỡ Active Action, xuất `.glb` đủ 100% clip rồi khôi phục lại trạng thái preview như cũ.

---

## 5. Lỗi `Unknown style '...'` khi vừa sửa code `core/` lúc Blender đang mở
- **Triệu chứng**: Vừa thêm style mới (ví dụ `kotte_horror`) nhưng bấm **Apply Clip** trong Blender báo `Unknown style`.
- **Nguyên nhân**: Blender giữ cache module Python (`addon.core.styles`) trong RAM từ lúc khởi động.
- **Cách phòng tránh (Đã fix ở v0.4)**:
  - `load_clip_from_file()` giờ tự động gọi `reload_core_modules()` trước mỗi lần Apply.
  - Ngoài ra có thêm nút **Reload Core** (biểu tượng vòng xoay) ngay đầu panel AnimForge.

---

## 6. Xương IK target bị tráo trục `Y/Z` (đấm tới trước lại giật lùi hoặc tụt xuống đất)
- **Triệu chứng**: Gán `loc` trên xương `IK_Hand`/`IK_Foot` theo tọa độ Armature `(dx, dy, dz)` nhưng tay/chân lại di chuyển sai trục (`dy` biến thành `Z`, `dz` biến thành `-Y`).
- **Nguyên nhân**: Trong Blender, trục cục bộ **`+Y` của xương luôn hướng từ `head → tail`**. Nếu tạo xương IK chỉ thẳng lên `+Z` (`tail = head + (0, 0, L), roll=0`), hệ trục cục bộ của xương bị xoay 90° so với Armature (`local Y = Armature Z`, `local Z = Armature -Y`).
- **Cách phòng tránh (Đã fix ở v0.5)**:
  - Khi tạo xương `IK_*` / `Pole_*` trong Edit Mode, luôn đặt **`tail = head + (0, +L, 0)`** với **`roll = 0.0`** để trục cục bộ `(X, Y, Z)` trùng khít 100% với Armature `(X, Y, Z)`.
  - Với rig import từ `.glb`, đo độ dài tay/chân theo khoảng cách khớp **`head → head`** (`upper_arm.head → forearm.head → hand.head`) thay vì tin vào `bone.length` do glTF importer tự sinh.

---

## 7. Checklist khi đưa `.glb` vào Godot 4
- [ ] Mở **Advanced Import Settings** của `.glb` → bật **Loop Mode: Linear** cho các clip lặp (`idle_*`, `walk_*`, `chase_*`, `claw_gate`).
- [ ] Tắt Loop cho các clip one-shot (`claw_l`, `claw_r`, `grab_bite`, `hit_stagger`, `death`).
- [ ] Với `death`: đảm bảo `AnimationTree` **không** tự chuyển ngược về `idle` sau khi chạy xong frame cuối.
- [ ] Kiểm tra `scale` keyframes (ở style `kotte` / `kotte_horror`): nếu gắn `BoneAttachment3D` làm hitbox lên đầu/ngực mà không muốn hitbox phình theo, tách hitbox lên node cha hoặc bỏ `scale` trên xương đó.
- [ ] Kiểm tra lại số lượng animation trong `AnimationPlayer` khớp đúng danh sách NLA Track đã xuất.


---

## 6. Lỗi IK ghi đè FK, Pole Flip & Quên soi Frame chuyển tiếp

- **Sai lầm / Triệu chứng 1:** Viết clip dùng FK (`rig.bend("upper_arm.L", ...)`) nhưng lên Blender tay/chân vẫn cứng đơ T-pose.
  → **Quy tắc đúng:** Nếu Armature đã bấm `Setup IK` (`AF_IK` constraint `influence = 1.0`), IK sẽ ghi đè 100% FK trên 4 chi. Phải dùng `rig.ik_to()` / `rig.ik_pos()` cho `IK_Hand.L/R`, `IK_Foot.L/R` (hoặc tắt `AF_IK` influence về `0.0` nếu muốn pure FK).
- **Sai lầm / Triệu chứng 2:** Đầu gối bị gập ngược như chân chim ở frame chuyển tiếp khi chân đi từ phía trước (*Passé*) vòng ra phía sau (*Arabesque*), dù `shin` đã khóa `0..145°`.
  → **Quy tắc đúng:** (1) Luôn đảm bảo `thigh.L/R` và `upper_arm.L/R` có giới hạn IK twist (`±45°` cho hông) bằng `ik_adapter.setup_humanoid_ik()`, và (2) Luôn thêm **1 keyframe trung gian quét vòng cung (arc)** thay vì để IK nội suy đường thẳng cắt ngang qua trục hông/pole.
- **Sai lầm / Triệu chứng 3:** Chỉ chụp preview 4 key pose chính (`F01, F20, F48, F78`) nên bỏ sót lỗi gãy khớp ở frame chuyển tiếp (`F64, F72`).
  → **Quy tắc đúng:** Chạy `python3 cli.py preview` chụp **cả key pose lẫn các frame chuyển tiếp giữa 2 pose lớn**, tự `read_file` ảnh kiểm tra khớp gối, cổ chân, cổ tay và mặt sàn `Z=0` trước khi báo hoàn tất.


---

## 7. Điểm tì mặt đất (Contact & Grounding Architecture)

- **Sai lầm / Triệu chứng:** Khi hạ `pelvis` (khuỵu gối / Demi-Plié), cộng thêm `+offset Z` lên `IK_Foot` vì tưởng `IK_Foot` là con của `pelvis` → bàn chân bị nhấc bay lơ lửng khỏi sàn `Z=0`, hoặc bàn chân nghiêng mũi theo ống chân.
- **Quy tắc đúng (đã cưỡng chế bằng kiến trúc):**
  1. `IK_Foot.L/R` là xương gốc độc lập (parent = `None`). Luôn dùng **`rig.ground("L"|"R"|"BOTH", start_f, end_f)`** cho mọi đoạn chân tì sàn — hệ thống tự giữ `Z=0`, đặt `CONSTANT` hold chống trôi Bezier, và bật `AF_GROUND_ROT` giữ lòng bàn chân áp phẳng xuống sàn.
  2. Chỉ dùng **`rig.shift_weight(frame, to=..., crouch=...)`** để hạ/dịch trọng tâm hông; không bao giờ cộng offset Z lên `IK_Foot` khi chân đang tì đất.
  3. Chỉ khai báo **`rig.airborne(start_f, end_f)`** khi nhân vật nhảy/bay/rơi. `cli.py preview` sẽ tự chạy `validate_ground_contacts()` và báo lỗi ngay nếu phát hiện chân bay, lún hoặc trượt.
