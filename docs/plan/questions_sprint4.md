# Câu hỏi Sprint 3 - Bug Fixes & Features

---

## 🐛 Bug 

1. Khi ghi đè, mặc dù đã ấn ghi đè và hệ thống hiện logs người dùng đã nhấn ghi đè nhưng vẫn xuất hiện lại hộp thoại hỏi ghi đè (xuất hiện lần 2 sau khi đã ấn ghi đè lần 1)


## 💡 Feature

1. Tôi muốn có thêm option xóa group và project. Hãy đề xuất cho tôi ý kiến nên thiết lập tính năng này như nào đi

---

## 🔍 Phân tích Bug #1

**Root cause**: Polling mỗi 2s gọi `pollMigrationStatus()` → check `status.has_conflicts` → show modal. Nhưng:
- `has_conflicts = True` được set ở backend nhưng **không bao giờ reset về False**
- Sau khi user bấm "Ghi đè", API `resolveConflict` trả về ngay, nhưng backend chưa kịp xử lý xong → poll tiếp → thấy project vẫn `status=conflict` → show modal LẦN 2

**Fix**: 
1. Frontend: Thêm biến `conflictShown` → chỉ show modal 1 lần cho mỗi project
2. Backend: Reset `has_conflicts` sau khi resolve

---

## 💡 Đề xuất Feature: Xóa Group & Project

### Thiết kế đề xuất:

**Ở bên Destination** (cột phải), khi projects đã hiện ra:
- Mỗi project có nút **🗑️ Xóa** bên phải
- Mỗi group header có nút **🗑️ Xóa group** (chỉ hiện khi group rỗng hoặc có option xóa cả children)
- Bấm xóa → popup xác nhận → xóa

### Câu hỏi:

### 1. Xóa group: nếu group còn chứa projects hoặc subgroups, muốn xử lý thế nào?
- A: Chỉ cho xóa group rỗng (không có project/subgroup)
- B: Xóa tất cả (xóa luôn projects + subgroups bên trong)
- C: Hỏi user chọn A hoặc B mỗi lần

**Trả lời:**
Hỏi user đi, nếu group rỗng thì cho xóa, nếu group không rỗng thì hỏi user có muốn xóa hết không

### 2. Tính năng xóa chỉ ở bên Destination hay cả Source?
- A: Chỉ Destination (an toàn hơn, source là nguồn gốc)
- B: Cả 2 bên

**Trả lời:**
chọn B cả 2 bên đi
### 3. Có cần ghi log khi xóa group/project không?
**Trả lời:**
Có, ghi log lại cho tôi