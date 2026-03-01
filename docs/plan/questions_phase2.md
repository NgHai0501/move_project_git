# Câu hỏi bổ sung - Phase 2: Làm rõ các câu hỏi user chưa hiểu

> **Hướng dẫn**: Tôi đã giải thích rõ hơn từng câu hỏi bên dưới. Vui lòng trả lời sau dòng `**Trả lời:**`.

---

## Câu 6 (từ Phase 1): Về quyền trên Git source và destination

**Giải thích:**
Khi bạn tạo Personal Access Token trên GitLab/GitHub, bạn cần chọn **scope** (phạm vi quyền) cho token đó.

Ví dụ trên **GitLab**, token có các scope như:
- `read_api` — chỉ đọc dữ liệu (danh sách project, group...)
- `api` — đọc + ghi (tạo project mới, push code...)
- `read_repository` — đọc repo
- `write_repository` — ghi repo

Ví dụ trên **GitHub**, token có các scope như:
- `repo` — toàn quyền trên repository
- `read:org` — đọc thông tin tổ chức

**Câu hỏi:** Tôi có nên tự động kiểm tra xem token có đủ quyền trước khi bắt đầu migration không? Nếu token thiếu quyền thì hiện thông báo lỗi cụ thể (ví dụ: "Token source thiếu quyền read_repository") hay chỉ cần báo lỗi chung?
**Trả lời:**
Tôi muốn hiểu hơn về câu hỏi này, nếu cần move từ src sang dest thì token của src cần quyền gì, token của dest cần quyền gì, hãy nói rõ hơn đi
---

## Câu 12 (từ Phase 1): Về Frontend framework

**Giải thích:**
Khi xây dựng giao diện web, có nhiều cách tiếp cận:

| Cách | Mô tả | Ưu điểm | Nhược điểm |
|------|--------|---------|------------|
| **Flask + Jinja2 template** | Backend Python render HTML trực tiếp | Đơn giản, 1 server duy nhất, dễ deploy | Giao diện ít mượt, mỗi thao tác reload trang |
| **FastAPI + HTML/CSS/JS thuần** | Backend API riêng, frontend dùng JS thuần gọi API | Nhẹ, không cần build, tương tác mượt hơn | Code JS có thể dài nếu UI phức tạp |
| **FastAPI + React/Vue** | Backend API riêng, frontend dùng framework JS hiện đại | UX mượt nhất, component tái sử dụng | Cần cài Node.js, phức tạp hơn, 2 server |

**Câu hỏi:** Vì bạn nói giao diện đơn giản dễ dùng, tôi đề xuất **FastAPI (backend) + HTML/CSS/JS thuần (frontend)** — tương tác mượt mà không cần cài Node.js. Bạn có đồng ý không, hay muốn dùng cách khác?

**Trả lời:**
oke chọn fastapi + html/css/js thuần
---

## Câu 16 (từ Phase 1): Về công nghệ Backend

**Giải thích:**
Hai lựa chọn phổ biến cho Python backend:

| Tiêu chí | **Flask** | **FastAPI** |
|----------|-----------|-------------|
| Tốc độ xử lý | Bình thường (sync) | Nhanh hơn (async native) |
| Hỗ trợ async | Cần thêm extension | Có sẵn, native |
| Auto API docs | Không có | Có Swagger UI tự động |
| Học & sử dụng | Dễ, cộng đồng lớn | Dễ, docs rất tốt |
| Phù hợp cho | Web app truyền thống | API server, real-time |

**Đề xuất:** Với ứng dụng này cần gọi API GitLab/GitHub liên tục và xử lý migration có thể mất thời gian, **FastAPI** sẽ tối ưu hơn vì hỗ trợ async native (gọi nhiều API cùng lúc mà không bị block).

**Câu hỏi:** Bạn chọn **FastAPI** hay **Flask**?

**Trả lời:**
dùng fastapi đi, nhưng lưu ý là ghi ra những project nào đã xong, đang move và chưa move để tôi nhìn rõ hơn và oke hơn
---

## Câu 19 (từ Phase 1): Về xử lý bất đồng bộ

**Giải thích:**
Khi bạn chọn move **nhiều project cùng lúc** (ví dụ 50 repos), có 2 cách xử lý:

**Cách 1 — Đồng bộ (Synchronous):**
- Bạn bấm nút "Move" → trình duyệt chờ → xử lý xong 50 repos → mới trả kết quả
- ❌ Vấn đề: Nếu mất 30 phút, trình duyệt sẽ bị timeout, user không biết tiến độ

**Cách 2 — Bất đồng bộ (Asynchronous / Background Job):**
- Bạn bấm nút "Move" → server nhận yêu cầu, trả lời ngay "Đang xử lý"
- Server xử lý ngầm ở background, cập nhật progress bar
- ✅ User thấy tiến độ real-time: "Đang move repo 15/50..."
- ✅ Không bị timeout, có thể đóng trình duyệt rồi mở lại xem

**Câu hỏi:** Bạn muốn dùng **Cách 2 (bất đồng bộ)** để có progress bar real-time không? (Bạn đã nói muốn có progress bar ở câu 13, nên tôi đề xuất chọn cách 2)

**Trả lời:**
oke, dùng cách 2 đi, nhưng lưu ý là ghi ra những project nào đã xong, đang move và chưa move để tôi nhìn rõ hơn và oke hơn
---

## Câu 20 (từ Phase 1): Về giới hạn kích thước và số lượng

**Giải thích:**
Khi move project, có thể gặp các tình huống:

- **Repo rất lớn** (ví dụ 10GB): Clone sẽ mất rất lâu và tốn dung lượng ổ đĩa tạm
- **Move quá nhiều repo cùng lúc** (ví dụ 200 repos): Server có thể bị quá tải, hết RAM/CPU

**Câu hỏi:**
1. Có nên đặt **giới hạn số repo** được move trong 1 lần không? (Ví dụ: tối đa 50 repos/lần)
2. Có nên **cảnh báo** khi repo quá lớn (ví dụ > 1GB) trước khi bắt đầu clone không?
3. Hay không giới hạn gì, cứ để user tự quyết định?

**Trả lời:**
Tôi chưa hiểu kĩ ý lắm, nếu muốn move từ group/subgroup mà có khoảng 51 repos mà ví dụ có 50 repos thì sao? Tôi nên xử lí như nào?
---

## Câu hỏi bổ sung mới

### 21. Về Gitea và Bitbucket
Bạn có nói hỗ trợ GitLab và GitHub. Vậy có cần hỗ trợ thêm **Gitea** và **Bitbucket** ngay từ phiên bản đầu không? Hay chỉ cần GitLab + GitHub trước, rồi thêm sau?

**Trả lời:**
gitlab và github trước, còn gitea và bitbucket thì chưa cần

### 22. Về giao diện hiển thị Source và Destination
Bạn muốn giao diện hiển thị như thế nào? Ví dụ:
- **Kiểu 2 cột**: Bên trái là Source (danh sách project), bên phải là Destination (chọn group đích)
- **Kiểu wizard/step-by-step**: Step 1 → Cấu hình kết nối, Step 2 → Chọn source, Step 3 → Chọn destination, Step 4 → Xác nhận & Move
- **Kiểu khác**: Mô tả ý bạn

**Trả lời:**
hiển thị 2 cột, group/subgroup/project ở source, group/subgroup ở dest, có thể chọn nhiều project để move, chọn all. Bên dưới có 1 phần để ghi process đang xảy ra, có progress bar để hiển thị tiến độ, có logs để hiển thị lỗi (phần dưới để hiển thị process đang xảy ra, có thể cuộn lên để xem lại process đã xảy ra)
### 23. Về ngôn ngữ giao diện
Giao diện hiển thị **tiếng Việt** hay **tiếng Anh**?

**Trả lời:**
Tiếng việt