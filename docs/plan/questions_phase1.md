# Câu hỏi làm rõ yêu cầu - Phase 1: Tổng quan dự án

> **Hướng dẫn**: Vui lòng thêm câu trả lời bên dưới mỗi câu hỏi (sau dòng `**Trả lời:**`).
> Sau khi trả lời xong, báo lại cho tôi để đọc và tiếp tục lên plan.

---

## 🔹 Về nền tảng Git

### 1. Git source và Git destination là **GitLab, GitHub, Gitea, hay Bitbucket**? Hay cần hỗ trợ nhiều loại?
**Trả lời:**
Có thể thêm tính năng chọn đi, có thể move từ gitlab sang github, hoặc ngược lại, hoặc từ github sang github, hoặc từ gitlab sang gitlab.

### 2. Git source và destination là **self-hosted** hay dùng **cloud** (gitlab.com, github.com)?
**Trả lời:**
Có thể thêm tính năng chọn đi, có thể move từ self-hosted sang cloud, hoặc ngược lại, hoặc từ cloud sang cloud, hoặc từ self-hosted sang self-hosted.

### 3. Bạn đã có **URL** cụ thể cho cả Git source và destination chưa?
**Trả lời:**
Có url cụ thể cho cả git source và destination.
---

## 🔹 Về xác thực & quyền

### 4. Xác thực bằng **Personal Access Token**, **OAuth**, hay **SSH key**?
**Trả lời:**
dùng persional access token đi

### 5. Token/credentials sẽ được lưu ở đâu? (file `.env`, database, nhập trực tiếp trên UI?)
**Trả lời:**
lưu trong file .env, bạn chỉ cần tạo biến trong code và hàm load_dotenv, việc tạo file .env, copy file .env.example sang .env và sửa là tôi làm.

### 6. User cần **quyền gì** trên Git source (read) và Git destination (write/admin)?
**Trả lời:**
Hãy thêm mô tả cho câu hỏi này đi, tôi không hiểu ý bạn lắm.
---

## 🔹 Về chức năng "Move"

### 7. "Move" ở đây có nghĩa là gì? **Copy** (giữ nguyên ở source) hay **chuyển hoàn toàn** (xóa ở source sau khi copy)?
**Trả lời:**
Là copy 

### 8. Có cần giữ nguyên **lịch sử commit** (git history) không?
**Trả lời:**
Có

### 9. Có cần move cả **issues, merge requests, wiki, CI/CD config** hay chỉ source code?
**Trả lời:**
sources code và lịch sử commit

### 10. Nếu project đã tồn tại ở destination, xử lý thế nào? **Ghi đè, bỏ qua, hay thông báo lỗi?**
**Trả lời:**
Thông báo lỗi và hỏi user có muốn ghi đè không, nếu có thì ghi đè, nếu không thì bỏ qua, cuối cùng thì tổng kết lại xem project nào đang bị lỗi để tôi kiểm tra

### 11. Có cần giữ nguyên **cấu trúc group/subgroup** ở destination giống source không?
**Trả lời:**
Có, ngoài ra bên dest thì hãy thêm tính năng chọn group/subgroup để move vào, có thêm option root group để chọn nếu muốn move và root group. Có tính năng tạo mới group/subgroup nếu chưa có để hiện group/subgroup đó lên cho user chọn.
---

## 🔹 Về Frontend/UI

### 12. Frontend dùng **framework** nào? (Flask template, React, Vue, hay HTML/CSS/JS thuần?)
**Trả lời:**
Hãy nêu rõ hơn câu hỏi này đi, tôi không hiểu ý bạn lắm.

### 13. UI cần có tính năng gì ngoài hiển thị group/subgroup/project? (search, filter, chọn nhiều project, progress bar, logs?)
**Trả lời:**
Có phần tích hợp với gitlab, github, gitea, bitbucket để lấy danh sách group/subgroup/project, có thể chọn nhiều project để move, chọn all, có progress bar để hiển thị tiến độ, có logs để hiển thị lỗi.

### 14. Có cần **đăng nhập/phân quyền** trên giao diện web không?
**Trả lời:**
basic auth ghi vào file .env đi
### 15. Giao diện cần hỗ trợ **dark mode** không? Có yêu cầu đặc biệt về UI/UX không?
**Trả lời:**
không cần, giao diện đơn giản, dễ dùng là được
---

## 🔹 Về kỹ thuật & vận hành

### 16. Backend dùng **Flask hay FastAPI**?
**Trả lời:**
hãy nói rõ hơn về công nghệ đi, để tôi xem nào tối ưu để xử lí
### 17. Có cần **database** để lưu lịch sử migration không?
**Trả lời:**
Ghi vào thư mục logs đi, logs migration là oke
### 18. Ứng dụng chạy trên **local** hay deploy lên **server**? Cần Docker không?
**Trả lời:**
Tôi sẽ thực thi trên docker, chạy container python, mount thư mục code vào và expose port ra ngoài để sử dụng test trước

### 19. Khi move project lớn, có cần xử lý **bất đồng bộ** (async/background job) không?
**Trả lời:**
Là sao, hãy nói rõ hơn đi, tôi không hiểu ý bạn lắm.

### 20. Có giới hạn **kích thước repo** hoặc **số lượng project** được move cùng lúc không?
**Trả lời:**
Là sao, hãy nói rõ hơn đi, tôi không hiểu ý bạn lắm.
