# Câu hỏi Sprint 2 - Bug Fixes & Features

> **Hướng dẫn**: Trả lời sau dòng `**Trả lời:**`, xong báo tôi.

---

## 🐛 Bug #1: Token scope check quá strict

**Phân tích**: Tôi đã tìm ra nguyên nhân. Logic hiện tại kiểm tra exact match hoặc parent scope nhưng bị lỗi logic. Ví dụ: `admin:org` bao gồm `read:org`, `write:org` nhưng code không nhận ra.

**Kế hoạch sửa**: Tôi sẽ xây map parent-child scope cho GitHub:
- `admin:org` → bao gồm `write:org`, `read:org`
- `repo` → bao gồm `repo:status`, `repo_deployment`, v.v.

### 1. Ngoài `admin:org` bao gồm `read:org`, còn trường hợp nào khác bạn gặp phải không?
**Trả lời:**
trong gitlab cũng tương tự
---

## 🐛 Bug #2: Push lỗi nhưng project trống vẫn tồn tại ở dest

**Phân tích**: Code hiện tại tạo project ở dest TRƯỚC khi clone/push. Nếu push fail → project trống nằm lại.

**Kế hoạch sửa**: Nếu push fail → tự động xóa project trống đã tạo ở dest.

### 2. Khi push lỗi, ngoài xóa project trống, bạn có muốn hiện thêm nút "Thử lại" (retry) cho project đó không?
**Trả lời:**
không cần
### 3. Nếu xóa project trống cũng bị lỗi (ví dụ mất mạng), bạn muốn xử lý thế nào? Chỉ cần log cảnh báo hay dừng migration?
**Trả lời:**
cái này bạn hãy đề xuất gì đó đi, tôi chưa nghĩ nên xử lí thế nào
---

## 🐛 Bug #3: Project trống không hiện khi tải lại danh sách dest

**Phân tích**: Nguyên nhân có thể do:
- GitHub API cần thời gian propagate sau khi tạo project
- Hoặc project trống (empty repo) bị filter bởi API params

### 4. Project trống không hiện ở dest — bạn gặp vấn đề này ở GitLab hay GitHub?
**Trả lời:**
ở gitlab
### 5. Khi bấm "Tải danh sách" ở dest lần thứ 2 (sau vài giây), project trống có hiện ra không?
**Trả lời:**
không hiện
---

## 🐛 Bug #4: Bỏ source/dest config khỏi .env, nhập trên UI

**Phân tích**: Hiện tại `.env` chứa `SOURCE_TYPE`, `SOURCE_URL`, `SOURCE_TOKEN`, `DEST_TYPE`, `DEST_URL`, `DEST_TOKEN`. User muốn chỉ giữ `BASIC_AUTH_USER` và `BASIC_AUTH_PASS`.

### 6. Khi chỉ nhập trên UI, token có được lưu lại (nhớ sau khi reload trang) không? Hay mỗi lần mở trang đều phải nhập lại?
**Trả lời:**
nhập lại
### 7. Bạn có muốn lưu cấu hình (URL + type, KHÔNG lưu token) vào localStorage của trình duyệt để không phải nhập lại URL mỗi lần mở?
**Trả lời:**
nhập lại
### 8. Nếu không dùng .env cho token nữa, thì token sẽ được gửi từ browser → backend qua mỗi API call. Bạn có lo về bảo mật không? (Lưu ý: đã có Basic Auth bảo vệ UI)
**Trả lời:**
nhưng lưu vào rồi tôi lại nhập lại sao? Hãy đề xuất ý kiến của bạn đi
---

## 🆕 Feature #1: Nút Undo (xóa project đã chuyển)

### 9. Nút Undo xuất hiện ở đâu? 
- A: Một nút "Undo tất cả" ở cuối sau khi migration xong
- B: Mỗi project có nút undo riêng trong danh sách kết quả
- C: Cả A và B

**Trả lời:**
cuối đi
### 10. Khi Undo, user cần xác nhận trước khi xóa không? (Popup "Bạn chắc chắn muốn xóa project X ở destination?")
**Trả lời:**
cần
### 11. Undo có xóa cả group/subgroup đã tạo ở dest không? Nếu group đó còn chứa project khác (không phải do migration tạo), thì sao?
**Trả lời:**
tùy vào nút undo là undo tất cả hay undo từng project, tất cả thì xóa hết còn nếu xóa project thì xóa project đó thôi
### 12. Undo chỉ hoạt động ngay sau migration xong, hay có thể undo migration cũ (từ lần trước)?
**Trả lời:**
hãy đề xuất cho tôi thêm ý kiến đi
### 13. Nếu project ở dest đã được người khác commit thêm code sau khi migration xong, Undo có nên cảnh báo không?
**Trả lời:**
hãy đề xuất cho tôi thêm ý kiến đi
---

## 🆕 Feature #2: Hiển thị tổng số project

### 14. "Tổng số project tài khoản đang nhìn thấy" — hiển thị ở đâu trên UI?
- A: Ở header/trên cùng (ví dụ: "Source: 150 projects | Dest: 89 projects")
- B: Ở mỗi group (ví dụ: "Group A (23 projects)")
- C: Cả A và B

**Trả lời:**
C đi
### 15. Tổng số project chỉ đếm ở source, hay cả source và dest?
**Trả lời:**
cả 2
---

## 📋 Câu hỏi phụ

### 16. Bạn có muốn tôi thay đổi thứ tự migration flow không? Ví dụ: Clone TRƯỚC, tạo project ở dest SAU (khi clone thành công) — để tránh tạo project trống khi clone fail?
**Trả lời:**
Có
### 17. Hiện tại source projects được hiển thị khi bấm vào group. Bạn có muốn thêm nút "Tải tất cả projects" để load hết project một lần không?
**Trả lời:**
Hãy đề xuất cho tôi thêm ý kiến đi, tôi chưa nghĩ ra
### 18. Có issue gì khác bạn gặp khi test mà chưa nêu ra không?
**Trả lời:**
Push thất bại: fatal: unable to access 'http://b32cc337a03f
mặc dù tôi để url là http://host.docker.internal:80 mà sao bị đổi sang thành thế này khi push (đây là url của dest)