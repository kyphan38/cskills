---
summary: Đánh giá việc dùng AI, gợi ý cải thiện, chỉ áp dụng cái bạn duyệt
family: upkeep
order: 2
---

## Dùng khi

Khoảng mỗi tháng một lần, hoặc khi bạn thấy tốn quota, hay phải sửa đi sửa lại

## Lệnh

- `/usage-review` - Chạy lại dashboard và insights, rồi đưa gợi ý
- `/usage-review --no-insights` - Dùng báo cáo insights cũ, không tốn thêm quota

## Các bước

1. Đọc lần đánh giá trước, chạy lại dashboard và insights
2. Xem 3 điểm (Results, Thrift, Few bugs), tìm chỗ tốn và lỗi lặp lại
3. Đưa tối đa 5 gợi ý, ghi rõ được gì và đánh đổi gì
4. Chờ bạn chọn, chỉ làm cái được duyệt
5. Ghi lại để lần sau so sánh

## Ví dụ

### Đánh giá hằng tháng

```input
/usage-review
```

```output
1. Sang session mới khi context gần 250k (được: ít tốn; đánh đổi: phải ghi plan)
2. Sửa bug xong thì tìm chỗ tương tự (được: ít sửa lại; đánh đổi: thêm ít token)
Bạn duyệt số nào?
```

## Lưu ý

- Gợi ý ở mức vừa phải, không ép tối ưu làm giảm chất lượng
- Không gợi ý nới quyền hay tắt bảo vệ
- Báo cáo có nội dung chat nên chỉ để trên máy
