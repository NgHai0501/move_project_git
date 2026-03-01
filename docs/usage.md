# Hướng dẫn sử dụng - Git Migration Tool

## Tổng quan giao diện

Giao diện gồm 3 phần:
1. **Cấu hình kết nối** (trên cùng): Nhập URL + Token cho Source và Destination
2. **2 cột chính** (giữa): Bên trái = Source, bên phải = Destination
3. **Tiến trình** (bên dưới): Progress bar + logs real-time

## Quy trình sử dụng

### 1. Cấu hình kết nối
- Chọn loại Git (GitLab/GitHub) cho Source và Destination
- Nhập URL và Personal Access Token
- Bấm **"Kiểm tra kết nối"** để xác nhận token hợp lệ

### 2. Tải danh sách
- Bấm **"Tải danh sách"** ở cả Source và Destination
- Source: Hiển thị tree group/subgroup, bấm vào group để xem projects
- Destination: Hiển thị danh sách groups để chọn đích

### 3. Chọn projects cần chuyển
- Tick checkbox từng project hoặc bấm **"Chọn tất cả"**
- Số lượng project đã chọn hiển thị ở góc phải

### 4. Chọn đích (Destination)
- Click vào group ở cột phải để chọn làm đích
- Chọn **"Root (gốc)"** nếu muốn move vào root level
- Bấm **"Tạo Group mới"** nếu cần tạo group mới

### 5. Bắt đầu chuyển
- Bấm nút **"Bắt đầu chuyển"**
- Xác nhận thông tin trong popup
- Theo dõi tiến trình ở panel bên dưới

### 6. Xử lý xung đột
- Nếu project đã tồn tại ở destination → popup hỏi:
  - **Ghi đè**: Xóa project cũ, tạo mới
  - **Bỏ qua**: Không xử lý, chuyển sang project tiếp theo

### 7. Kết quả
- Tổng kết hiển thị: ✅ Thành công / ⚠️ Bỏ qua / ❌ Lỗi
- Xem chi tiết logs ở console bên dưới
- Logs cũng được lưu vào file trong thư mục `logs/`

## Trạng thái project

| Trạng thái | Ý nghĩa |
|-----------|---------|
| ⏳ Chờ | Đang chờ xử lý |
| 📥 Đang clone | Đang clone từ source |
| 📤 Đang push | Đang push lên destination |
| ✅ Xong | Hoàn thành |
| ⚠️ Xung đột | Project đã tồn tại, chờ quyết định |
| ⏭️ Bỏ qua | User chọn bỏ qua |
| ❌ Lỗi | Có lỗi xảy ra |
