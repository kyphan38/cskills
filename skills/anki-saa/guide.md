---
summary: Biến phụ đề khóa học AWS SAA thành thẻ Anki kiểu tình huống, có kiểm tra với tài liệu AWS
family: anki
order: 5
---

## Dùng khi

Bạn học AWS Solutions Architect Associate (SAA-C03) bằng khóa video có phụ đề `.srt` và muốn ôn bằng Anki. Skill đọc vài bài mỗi lần, kiểm tra kiến thức với tài liệu AWS, rồi viết ít thẻ nhưng đúng kiểu đề thi

## Lệnh

- `/anki-saa init <thư mục srt>` - Đọc danh sách bài, chia nhóm, tạo 3 deck
- `/anki-saa batch 7-10` - Làm thẻ cho các bài 7 đến 10 và cho xem trước
- `/anki-saa push` - Đưa thẻ đã duyệt vào Anki
- `/anki-saa miss <câu hỏi>` - Làm 1 đến 2 thẻ từ câu làm sai trong đề thử
- `/anki-saa gaps` - Tìm dịch vụ có trong đề mà khóa học không dạy

## Các bước

1. Mở Anki (cần add-on AnkiConnect) và chạy `init` một lần
2. Xem 3 đến 6 video cùng chủ đề, ghi `??` ở chỗ chưa hiểu
3. Chạy `batch`, xem thẻ, bỏ hoặc sửa thẻ theo số
4. Duyệt xong thì chạy `push`
5. Làm đề thử mỗi cuối tuần, câu sai thì dùng `miss`

## Ba deck

| Deck | Nội dung |
|---|---|
| `aws saa::1 lessons` | Thẻ từ khóa học, chia theo nhóm rồi theo video |
| `aws saa::2 gaps` | Dịch vụ khóa học thiếu |
| `aws saa::3 exam misses` | Thẻ từ câu làm sai |

## Ví dụ

### Một thẻ

```input
## 0202.1 | scenario | resilient | rds
Q: A bad deployment corrupts data in an RDS database. The team has a read replica and automated backups. How should they recover the data?
A: Use **point-in-time recovery** to restore to just before the deployment.
T: Do not promote the replica. The bad data was probably copied there too.
V: corrupt = làm hỏng dữ liệu
E: A read replica copies every change, so it copies bad writes too. Backups keep the past, so RDS can rebuild the database as it was at the time you choose.
X:
> 14:00  bad deployment changes the orders table
> 14:01  the replica has the same bad data
> 14:30  restore to 13:59 -> new DB instance with good data
C: **accidental delete** or **corrupted data** points to backups, not replicas.
S: Lesson 0202, 0203. RDS docs: Point-in-time recovery
```

```output
Mặt trước: tình huống
Mặt sau: Answer (phần tự chấm), Why, Trap, Words
Bấm để mở: Explain, Example, Exam clue
Cuối thẻ: nguồn
```

## Lưu ý

- Phần Explain + example mặc định đóng, chỉ mở khi trả lời sai hoặc chưa hiểu
- Thẻ chỉ vào Anki sau khi bạn duyệt
- Mỗi lần khoảng 6 đến 10 thẻ. Ý không làm thẻ vẫn được ghi lại kèm lý do trong file `_points.md`
- Phụ đề có thể sai và khóa học có thể cũ, nên con số, mã hóa, backup và giá trị mặc định luôn được kiểm tra với tài liệu AWS. Thẻ khác với khóa học có tag `updated`
- Thẻ viết bằng tiếng Anh đơn giản (B1 đến B2), dễ đọc thành tiếng, tiếng Việt chỉ để giải thích từ khó
- File làm việc nằm ở `~/Documents/anki-saa/`, không ghi vào repo
- Cần có skill `anki-tech` ở cạnh vì dùng chung code
