---
summary: Hỏi bất kỳ kiến thức DevOps nào, trả lời bằng ví dụ và output dễ hình dung
family: study
order: 1
---

## Dùng khi

Bạn muốn hiểu một khái niệm DevOps, SRE, cloud hoặc AI infra, muốn được hỏi để ôn, hoặc cần gỡ lỗi nhanh. Cứ hỏi bình thường, không cần nhớ lệnh

## Lệnh

- `/devops-tutor <câu hỏi>` - Giải thích: trả lời ngắn, hình dung, ví dụ có output, lý do, khi nào hỏng
- `/devops-tutor quiz <chủ đề>` - Hỏi từng câu dựa trên thẻ Anki, thẻ yếu trước
- `/devops-tutor mock <chủ đề>` - Phỏng vấn thử bằng tiếng Anh, chấm điểm ở cuối
- `/devops-tutor urgent <sự cố>` - Trả lời ngay: nguyên nhân, lệnh kiểm tra, cách sửa
- `/devops-tutor recap` - Liệt kê chỗ còn yếu và lưu lại cho lần sau

## Những cách dùng khác

- Tự giải thích một khái niệm rồi nhờ kiểm tra: skill nói chỗ đúng, chỗ sai, và cách tự kiểm chứng
- Dán một lệnh hoặc log để học: skill hỏi bạn đoán trước một lần, rồi mới giải thích
- Chưa hiểu thì nói "chưa hiểu": skill đổi ví dụ khác, không lặp lại câu cũ
- Xin câu trả lời mẫu bằng tiếng Anh: câu ngắn dễ nói, có "nếu A, nếu B", câu hỏi đào sâu và một cụm từ nâng cấp nhỏ

## Mỗi mảng giải thích một kiểu

| Mảng | Đi theo |
|---|---|
| Linux | Một process từ lúc chạy tới lúc thoát |
| Networking, DNS | Một gói tin hoặc một tên miền qua từng chặng |
| Containers | Một process, nhìn từ trong container và từ máy chủ |
| Kubernetes | Một Pod từ `kubectl apply` tới lúc chạy, đọc Events |
| Terraform | Một resource ở ba nơi: code, state, thực tế |
| CI/CD, Git | Một commit từ lúc push tới production |
| AWS | Một API call qua IAM, hoặc một request qua VPC |
| Observability | Một lỗi từ alert tới log, có phép tính |
| Security | Kẻ tấn công hoặc một secret |
| LLM serving | Một request qua prefill và decode, có phép tính |

## Ví dụ

### Hỏi một khái niệm

```input
/devops-tutor readiness với liveness probe khác gì nhau?
```

```output
Readiness hỏi "gửi request vào được chưa?". Liveness hỏi "có cần restart không?".

App mất 40 giây để nạp cache, lúc đó readiness fail:
NAME    READY   STATUS    RESTARTS
web-1   0/1     Running   0
0/1: chưa nhận traffic. RESTARTS 0: container vẫn chạy tiếp.
```

## Lưu ý

- Phần quiz cần mở Anki có add-on AnkiConnect. Skill chỉ đọc thẻ, không sửa
- Chỗ còn yếu lưu ở `~/Documents/devops-tutor/weak-spots.md`
- Output nào không chạy thật sẽ được ghi là output mẫu
- Đừng dán mật khẩu, token, account ID hoặc hostname nội bộ
- Muốn làm thẻ mới từ chủ đề vừa học thì dùng `/anki-tech`
