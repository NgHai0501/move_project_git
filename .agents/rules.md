# Project Rules

## 1. Không được chỉnh sửa file `.env`
- **Tuyệt đối không** đọc, sửa đổi, xóa, hoặc tạo mới file `.env` dưới bất kỳ hình thức nào.
- Nếu cần thay đổi biến môi trường, chỉ được **hướng dẫn** user tự thực hiện thay đổi.

## 2. Luôn hỏi rõ trước khi code
- Trong giai đoạn **lên plan (PLANNING)**, phải đặt hết các câu hỏi cần thiết để giải đáp mọi thắc mắc **trước khi** chuyển sang giai đoạn viết code (EXECUTION).
- Không được giả định ý định của user — nếu chưa rõ (tối thiểu 15 câu hỏi về các vấn đề có thể xảy ra trong một giai đoạn trong plan), **hỏi trước**. Ngoài ra hãy đưa ra thêm các đề xuất để user có thể lựa chọn.
- Chỉ bắt đầu code khi đã nhận được xác nhận từ user rằng plan đã đủ rõ ràng.

## 3. Luôn ghi context lại
- Luôn luôn ghi lại để sau nếu user có yêu cầu thay đổi thì sẽ dễ dàng thay đổi theo context đã ghi lại và agent sẽ nhanh chóng nắm bắt được context và thực hiện yêu cầu của user trong thư mục context và dưới dạng file markdown.

## 4. Luôn ghi lại docs đầy đủ
- Luôn luôn ghi lại docs đầy đủ về những gì đã làm và những gì cần làm trong thư mục docs của code. Luôn là file markdown và cấu trúc theo plan đã xây dựng từ đầu
