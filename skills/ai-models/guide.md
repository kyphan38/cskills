---
summary: Thử model Gemini mới trên prompt thật của 7 app, rồi đề xuất giữ hay đổi
family: ai-models
order: 1
---

## Dùng khi

Google ra model mới, đổi giá, hoặc bạn muốn cắt bớt tiền AI

## Lệnh

- `/ai-models` - Chỉ kiểm tra model đang dùng còn chạy tốt không
- `/ai-models gemini-4-neon gemini-4-carbon` - Thử thêm các model mới

## Các bước

1. Đọc bảng giá chính thức, cập nhật bảng giá trong ai-evals
2. Kiểm tra danh sách task còn khớp với code các app không
3. Vòng 1 (rẻ, vài cent): chạy 1 lần, chỉ các task cùng nhóm model, rồi báo kết quả và giá vòng 2
4. Vòng 2 (đầy đủ): chỉ model qua được vòng 1, chạy 2 lần cạnh model hiện tại
5. Đọc báo cáo: đúng hay sai, nhanh hay chậm, bao nhiêu tiền mỗi lần gọi
6. Đọc kỹ các bài viết (phân tích nhật ký, chấm bài) đặt cạnh nhau
7. Đưa bảng đề xuất từng task và hỏi bạn trước khi đổi app nào

## Ví dụ

### Thử hai model mới

```input
/ai-models gemini-4-neon gemini-4-carbon
```

```output
cogi/coach:analytical - giữ hydrogen:medium (neon tốt ngang nhưng đắt gấp 2)
hodi/analyze - đổi argon sang neon:low (chất lượng ngang, rẻ hơn 30%)
Lỗi tìm thấy: cogi reframe tình huống nặng báo lỗi thay vì lời nhắn hỗ trợ
```

## Lưu ý

- Dữ liệu test đều là dữ liệu giả, không dùng nhật ký hay tiền thật
- Một lần chạy đủ khoảng 250 lần gọi, tốn khoảng 1-3 USD
- Chạy bằng key riêng của project "evals" (`upkeep/ai-evals/.env.local`), không dùng key chung của các app
- Không tự đổi model trong app, luôn hỏi trước
