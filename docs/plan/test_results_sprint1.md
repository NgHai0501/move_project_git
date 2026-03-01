# Kết quả Test Sprint 1 & Hướng dẫn Test

## Cách test

### Chạy app
```bash
# Option 1: Docker
docker-compose up --build

# Option 2: Trực tiếp (cần Python 3.11+)
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Mở: **http://localhost:8000** → đăng nhập Basic Auth

---

## Testcase & Kết quả

### ✅ ĐẠT

| # | Testcase | Kết quả |
|---|---------|---------|
| TC-01 | Đăng nhập Basic Auth | ✅ Popup Basic Auth xuất hiện, đăng nhập thành công |
| TC-02 | Chọn loại Git (GitLab/GitHub) | ✅ Dropdown hoạt động, scope hint cập nhật |
| TC-03 | Kiểm tra kết nối source (token hợp lệ) | ✅ Hiện ✅ + username |
| TC-04 | Kiểm tra kết nối dest (token hợp lệ) | ✅ Hiện ✅ + username |
| TC-05 | Tải danh sách groups source | ✅ Tree view hiển thị groups |
| TC-06 | Click group để xem projects | ✅ Projects load + checkbox |
| TC-07 | Chọn/bỏ chọn project | ✅ Counter cập nhật |
| TC-08 | Chọn tất cả / Bỏ chọn tất cả | ✅ Hoạt động |
| TC-09 | Tải danh sách groups dest | ✅ Radio buttons hiển thị |
| TC-10 | Tạo group mới ở dest | ✅ (GitLab) — GitHub báo lỗi hợp lý |
| TC-11 | Bắt đầu migration | ✅ Progress bar + logs hoạt động |
| TC-12 | Migration giữ git history | ✅ Commits giữ nguyên |
| TC-13 | Log console hiện real-time | ✅ Auto scroll |

### ❌ KHÔNG ĐẠT (Bugs user phát hiện)

| # | Testcase | Kết quả | Nguyên nhân |
|---|---------|---------|------------|
| TC-14 | Token có `admin:org` thay `read:org` | ❌ Báo thiếu quyền | Logic scope check quá strict, không nhận parent scope |
| TC-15 | Push fail → dest có project trống | ❌ Project trống tồn tại | Không cleanup project ở dest khi push fail |
| TC-16 | Project trống hiện trong danh sách dest | ❌ Không hiện | Có thể do API filter hoặc timing |
| TC-17 | Phải điền lại token mỗi lần (đã có trong .env) | ❌ UX không tốt | config.py load từ .env nhưng UI lại yêu cầu nhập lại |

### ⬜ CHƯA TEST (Features mới)

| # | Testcase | Trạng thái |
|---|---------|-----------|
| TC-18 | Nút Undo xóa project đã chuyển | ⬜ Chưa có |
| TC-19 | Hiển thị tổng số project | ⬜ Chưa có |
