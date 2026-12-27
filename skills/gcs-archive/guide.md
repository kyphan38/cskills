---
summary: Đặt tên, nén không mất dữ liệu, kiểm tra CRC và đẩy ảnh/video lên Google Cloud Storage ARCHIVE
family: gcs
order: 1
---

## Dùng khi

Bạn mới chép một loạt thư mục ảnh và video đặt tên nhanh (ví dụ vào `~/Downloads/gallery`), muốn chuẩn hóa tên theo cây thư mục lưu trữ trên Google Cloud Storage (`ARCHIVE`), nén `.zip` không mất dữ liệu, kiểm tra toàn vẹn rồi đẩy lên bucket và cập nhật mục lục `_index/`.

## Lệnh

- `/gcs-archive` - Quét thư mục nguồn, đối chiếu GCS, đề xuất tên chuẩn và chờ bạn duyệt
- `/gcs-archive review <thư mục>` - Chỉ định thư mục nguồn khác để kiểm tra và đề xuất tên
- `/gcs-archive run` - Thực thi toàn bộ quy trình sau khi bạn đã chốt bảng tên
- `/gcs-archive sync` - Đồng bộ lại cây thư mục rỗng ở local và `_index/` trên GCS mà không nén/upload lại

## Các bước

1. **Quét & Review**: đọc ngày chụp (`mdls` / `mtime`), số file, dung lượng từng thư mục; ngày chụp được đổi sang giờ địa phương; đối chiếu cấu trúc hiện có trên GCS để phát hiện trùng tên hoặc thư mục bị lệch với mirror ở local
2. **Chốt tên**: bạn duyệt hoặc sửa lại bảng đường dẫn đề xuất (thư mục trùng đợt cũ sẽ tự thêm hậu tố `_YYYY-MM` thay vì ghi đè)
3. **Sắp xếp & Nén**: di chuyển thư mục về đúng cấu trúc năm/nhóm; nếu bạn đồng ý thì xóa file phụ của Apple Photos (`.AAE`, `.DAT`), đổi tên ảnh lẫn lộn theo thứ tự chụp, và dừng lại để bạn tự lọc ảnh; sau đó chạy `zip-events.sh` (`zip -0 -r -X`, bỏ `.DS_Store`)
4. **Kiểm tra CRC**: chạy `verify-zips.py` ở chế độ full để so từng file trong `.zip` với file gốc
5. **Đẩy lên GCS**: upload từng file `.zip` với cờ `-n` (không ghi đè), đối chiếu lại dung lượng, MD5 và class `ARCHIVE` trên bucket
6. **Đồng bộ mirror & `_index/`**: tạo thư mục rỗng tương ứng trong local mirror, cập nhật `folders.txt`, `zips.csv`, `files.csv` và upload lại với class `STANDARD`

## Quy ước đặt tên

- Cấu trúc: `<year>/<year>_<category>/<year>_<category>_<name>.zip`
- Dấu `_` ngăn cách các cấp thư mục (thư mục con lặp lại toàn bộ tiền tố cha); dấu `-` (chữ thường, không dấu) ngăn cách các từ trong cùng một cấp
- Chuyến đi nhiều ngày chia theo ngày thì đánh số hai chữ số (`d01`, `d02`) để sắp xếp đúng thứ tự
- Khi backup thêm đợt mới cho một nhóm đã có file `.zip` trên GCS (như `self_misc` hoặc `work_<org>_misc`), gắn thêm hậu tố `_YYYY-MM` để không ghi đè dữ liệu `ARCHIVE` cũ

## Ví dụ

### Duyệt và đẩy một đợt ảnh mới

```input
/gcs-archive ~/Downloads/gallery
```

```output
Da quet 5 thu muc (84 file, 620 MB), tat ca chup trong 2026:
- travel_tokyo -> 2026/2026_trip/2026_trip_tokyo
- office_misc  -> 2026/2026_work/2026_work_acme/2026_work_acme_misc_2026-12 (trung dot cu)
Cho ban xac nhan truoc khi nen va upload.
```

## Lưu ý

- Cấu hình riêng (tên bucket, đường dẫn mirror, thư mục nguồn mặc định) nằm ở `~/.config/gcs-archive/config.json`, tách khỏi repo công khai
- File gốc và file `.zip` ở local luôn được giữ lại sau khi upload để bạn tự kiểm tra và xóa khi rảnh
- Ba file mục lục trong `_index/` luôn được lưu ở lớp `STANDARD` để đọc và cập nhật nhanh mà không phát sinh phí truy xuất `ARCHIVE`
