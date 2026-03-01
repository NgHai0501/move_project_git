# Hướng dẫn Test Sprint 2

## Cách chạy

```bash
# Docker
docker-compose up --build
# Hoặc trực tiếp
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Mở: **http://localhost:8000** → đăng nhập Basic Auth (user/pass trong `.env`)

---

## TC-14: Token scope check (admin:org thay read:org)

1. Vào GitHub → tạo token với scope: `repo` + `admin:org`
2. Nhập URL + token vào Source → Bấm "Kiểm tra kết nối"
3. **Expected**: ✅ Kết nối thành công (không báo thiếu read:org)

Tương tự cho GitLab: tạo token với scope `api`, dùng làm source
- **Expected**: ✅ Pass (vì `api` covers `read_api` + `read_repository`)

---

## TC-15: Push fail → không có project trống ở dest

1. Cấu hình source và dest, chọn 1 project lớn
2. Trong quá trình push, ngắt mạng hoặc để timeout
3. Kiểm tra dest → project trống đã bị xóa tự động
4. **Expected**: Dest không có project trống, log hiện thông báo cleanup

---

## TC-16: Project hiện đúng trong danh sách dest (GitLab)

1. Tạo 1 project trống ở dest GitLab (hoặc project có code)
2. Bấm "Tải danh sách" ở dest
3. Click vào group chứa project
4. **Expected**: Project hiện trong danh sách

---

## TC-17: Không cần token trong .env

1. Kiểm tra file `.env` → chỉ có `BASIC_AUTH_USER` + `BASIC_AUTH_PASS`
2. Khởi chạy app → đăng nhập → nhập URL + token trên UI
3. **Expected**: App hoạt động bình thường

---

## TC-20: URL push đúng trong Docker

1. Đặt dest URL = `http://host.docker.internal:80` (GitLab trong Docker)
2. Chọn project → bắt đầu chuyển
3. Kiểm tra log push → URL phải là `http://host.docker.internal:80/...`
4. **Expected**: Không hiện container ID (ví dụ `http://b32cc337a03f/...`)

---

## TC-21: Clone trước, tạo project sau

1. Chọn 1 project → bắt đầu chuyển
2. Quan sát log:
   - Dòng "📥 Đang clone..." phải xuất hiện TRƯỚC
   - Dòng "📤 Đang push..." xuất hiện SAU khi clone xong
3. **Expected**: Thứ tự: Clone → Check exists → Create → Push

---

## TC-22: Undo All

1. Chuyển 2-3 projects thành công
2. Sau khi migration xong → nút "↩️ Undo tất cả" xuất hiện
3. Bấm nút → popup xác nhận → OK
4. **Expected**: Tất cả projects bị xóa ở dest

---

## TC-23: Undo Single

1. Chuyển 2-3 projects thành công
2. Sau khi migration xong → mỗi project DONE có nút "↩️ Undo"
3. Bấm nút trên 1 project → popup xác nhận → OK
4. **Expected**: Chỉ project đó bị xóa, các project khác vẫn còn

---

## TC-24: Undo Confirm Dialog

1. Bấm nút Undo (all hoặc single)
2. **Expected**: Popup browser confirm xuất hiện trước khi thực hiện

---

## TC-25: Tổng project ở header cột

1. Nhập URL + token → "Kiểm tra kết nối" thành công
2. **Expected**: Sau khi check, header cột hiện badge "X projects | Y groups"
3. Kiểm tra cả Source và Dest

---

## TC-26: Số project mỗi group

1. "Tải danh sách" ở source
2. Click vào 1 group
3. **Expected**: Bên cạnh tên group hiện "(N)" — số project trong group

---

## TC-27: Nút "Tải tất cả"

1. "Tải danh sách" ở source
2. Bấm "📦 Tải tất cả"
3. **Expected**: Tất cả groups expand, projects hiện ra, có thể chọn tất cả

---

## TC-28: SessionStorage (URL + type)

1. Nhập URL + type cho source và dest
2. Refresh trang (F5)
3. **Expected**: URL + type vẫn còn, token phải nhập lại
4. Đóng tab → mở tab mới → URL + type đã mất (sessionStorage)
