# Câu hỏi Sprint 5 - Bug Fixes & Features

---

## 🐛 Bug 

1. Nút delete nên để ngoài cùng bên trái chứ, ngay sát chữ nhìn hơi chán
2. Phần logs tổng kết để chữ xanh lá cây chứ, chữ đỏ nhìn hơi sai sai vì đó không phải lỗi
3. Undo overwrite: lưu snapshot để khôi phục

## 💡 Feature

1. Nút "🗑️ Xóa đã chọn" ở src → **duyệt**
2. Bất kì lúc xóa gì luôn luôn hiện popup xác nhận muốn xóa không

---

## 📋 Flow chi tiết: Snapshot Undo Overwrite (A → Z)

### Bước 1: User chọn project & bấm "Bắt đầu chuyển"
```
User tích ☑️ project "my-app" ở Source
User bấm ➡️ "Bắt đầu chuyển"
```

### Bước 2: Clone từ Source
```
� Hệ thống clone mirror "my-app" từ Source → /tmp/migration/my-app/
✅ Clone thành công
```

### Bước 3: Check exists ở Dest
```
🔍 Kiểm tra: "my-app" đã tồn tại ở Destination?
→ CÓ → hiện popup ⚠️ "Project đã tồn tại! Ghi đè hay bỏ qua?"
```

### Bước 4: User bấm "Ghi đè"
```
User bấm 🔄 "Ghi đè"
```

### Bước 5: 📸 LƯU SNAPSHOT (bước mới)
```
📸 Lưu snapshot project cũ ở dest:
   → Clone mirror project CŨ từ Dest → /tmp/snapshots/{project_id}/
   → Lưu metadata: {project_id, project_name, project_path, snapshot_dir}
✅ Snapshot đã lưu
```

### Bước 6: Xóa project cũ ở Dest
```
🗑️ Xóa project cũ "my-app" ở Destination
✅ Đã xóa
```

### Bước 7: Tạo project mới ở Dest
```
📤 Tạo project "my-app" mới ở Destination
✅ Đã tạo
```

### Bước 8: Push từ Source clone → Dest
```
📤 Push mirror từ /tmp/migration/my-app/ → Destination
✅ Push thành công
```

### Bước 9: Migration xong, hiện nút Undo
```
✅ Hoàn thành! Hiện nút "↩️ Undo" bên cạnh project
```

---

### Khi user bấm "↩️ Undo" (project đã ghi đè):

### Bước U1: Xác nhận
```
Popup: "Bạn muốn undo? Sẽ khôi phục lại bản GỐC trước khi ghi đè."
User bấm OK
```

### Bước U2: Xóa bản mới ở Dest
```
🗑️ Xóa project "my-app" (bản mới) ở Destination
✅ Đã xóa
```

### Bước U3: Tạo lại project ở Dest
```
📤 Tạo lại project "my-app" ở Destination
✅ Đã tạo
```

### Bước U4: Push snapshot → Dest (khôi phục bản cũ)
```
📤 Push mirror từ /tmp/snapshots/{project_id}/ → Destination
✅ Đã khôi phục bản gốc!
```

### Bước U5: Dọn dẹp
```
🗑️ Xóa snapshot /tmp/snapshots/{project_id}/
✅ Undo hoàn tất
```

---

### Tóm tắt:

```
MIGRATE OVERWRITE:
Source clone → check dest → [SNAPSHOT dest cũ] → xóa cũ → tạo mới → push source → done

UNDO OVERWRITE:
xóa bản mới → tạo lại project → push snapshot → xóa snapshot → done
```

### 5. Flow này oke không? Duyệt để tôi code?

**Trả lời:**
flow này oke đó, duyệt