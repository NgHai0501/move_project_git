# Câu hỏi bổ sung - Phase 3: Giải đáp 2 câu cuối cùng

> **Hướng dẫn**: Đây là 2 câu hỏi cuối cùng cần làm rõ. Sau khi trả lời, tôi sẽ bắt đầu viết implementation plan.

---

## Câu 6 (giải thích lại): Quyền cụ thể cho Source Token và Destination Token

**Giải thích cụ thể:**

Khi move repo từ **Source → Destination**, mỗi bên cần token có quyền khác nhau:

### Token của Source (nơi lấy code):
Chỉ cần quyền **ĐỌC**:
- **GitLab**: scope `read_api` + `read_repository` (đọc danh sách group/project + clone repo)
- **GitHub**: scope `repo` (read) + `read:org` (đọc danh sách organization)

### Token của Destination (nơi đẩy code sang):
Cần quyền **GHI**:
- **GitLab**: scope `api` (tạo group/project mới + push code)
- **GitHub**: scope `repo` (tạo repo mới + push code) + `admin:org` (tạo organization nếu cần)

**Câu hỏi:**
1. Tôi sẽ ghi rõ hướng dẫn scope cần thiết vào docs và hiển thị trên UI khi user cấu hình. Bạn có đồng ý không?
2. Nếu token thiếu quyền, tôi nên **kiểm tra trước khi bắt đầu migration** và hiện lỗi cụ thể ("Token source thiếu quyền read_repository") — hay chỉ cần để lỗi tự xuất hiện khi chạy?

**Trả lời:**
1. đồng ý, nếu dùng gitlab thì hiển thị quyền cần thiết lập bên gitlab, nếu dùng github thì hiển thị quyền cần thiết lập bên github
2. kiểm tra trước khi bắt đầu migration và hiện lỗi cụ thể
---

## Câu 20 (giải thích lại): Về giới hạn số repo được move

**Giải thích bằng ví dụ cụ thể:**

Giả sử bạn chọn 1 group có **51 repos** và bấm "Move". Có 3 cách xử lý:

**Cách A — Không giới hạn, xử lý tuần tự:**
- Move lần lượt: repo 1 → xong → repo 2 → xong → ... → repo 51 → xong
- Mỗi lần chỉ clone + push **1 repo**, xong rồi xóa file clone tạm, rồi mới làm repo tiếp theo
- ✅ Không tốn nhiều ổ đĩa (chỉ giữ 1 repo tạm tại một thời điểm)
- ✅ Move bao nhiêu repo cũng được
- ⏳ Chậm hơn vì làm từng cái một

**Cách B — Không giới hạn, xử lý song song (3-5 repo cùng lúc):**
- Move song song: repo 1,2,3 cùng lúc → xong → repo 4,5,6 → ... → repo 51
- ✅ Nhanh hơn cách A (gấp 3-5 lần)
- ⚠️ Tốn nhiều RAM/CPU/ổ đĩa hơn

**Cách C — Giới hạn cứng:**
- Nếu chọn > 50 repos → báo lỗi "Chỉ được move tối đa 50 repos/lần"
- ❌ Không linh hoạt

**Đề xuất:** Tôi đề xuất **Cách A (tuần tự, không giới hạn)** cho phiên bản đầu — đơn giản, an toàn, user move bao nhiêu cũng được. Sau này nếu cần nhanh hơn thì nâng cấp lên Cách B.

**Câu hỏi:** Bạn chọn cách nào? A, B, hay C?

**Trả lời:**
chọn đề xuất của bạn
