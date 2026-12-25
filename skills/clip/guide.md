---
summary: Biến ảnh và clip iPhone thành video TikTok 9:16, làm kịch bản trước rồi mới dựng
family: clip
order: 1
---

## Dùng khi

Bạn có một thư mục ảnh và video từ một chuyến đi hoặc một buổi chạy, và muốn có một video dọc ngắn, chill, màu đồng bộ để lưu kỷ niệm hoặc đăng TikTok. Bạn chỉ cần duyệt. Skill làm phần còn lại, nhưng luôn **bàn kịch bản trước**, không dựng ngay.

## Lệnh

- `/clip scan <thư mục>` - Quét ảnh và clip, gom theo giờ thành từng khoảnh khắc, đo clip nào bị rung
- `/clip plan <tên>` - Viết kịch bản `storyboard.md` để bạn sửa
- `/clip render <tên>` - Dựng video theo kịch bản đã duyệt, tự xem lại từng cảnh, gửi bản xem trước
- `/clip render <tên> --only 1,4` - Dựng thử vài cảnh khi đổi màu hoặc chữ

## Các bước

1. **Scan**: skill đọc hết thư mục qua contact sheet (nhiều ảnh nhỏ ghép thành một tấm), nên tốn ít token
2. **Khoảnh khắc**: skill liệt kê mọi khoảnh khắc theo giờ, gồm địa điểm, chuyện gì xảy ra, số ảnh và clip, tấm nào tốt nhất, tấm nào bỏ và vì sao. Bạn chọn giữ khoảnh khắc nào
3. **Concept**: skill đề xuất template, hook mở đầu, mỗi khoảnh khắc cần mấy cảnh, độ dài, và gửi ảnh so sánh các bộ màu trên chính ảnh của bạn
4. **Kịch bản**: mỗi cảnh là một dòng, có cột "why" (vì sao có cảnh này). Ô nào skill không chắc thì để dấu `?`. Bạn sửa trong chat hoặc sửa thẳng file
5. **Dựng**: chỉ khi bạn nói "render". Skill tự kiểm tra chữ có che vật chính không, cảnh nào trùng, sai thứ tự giờ, hay quá tối
6. **Học**: góp ý của bạn được ghi vào `history.md`. Quy tắc nào dùng lâu dài sẽ được thêm vào `style.md`

## Màu

Chỉnh màu có 2 lớp, giống cách dân chỉnh màu chuyên nghiệp làm:

1. **Sửa riêng từng cảnh**. Skill đo từng ảnh và clip, rồi tự sửa: bớt ám màu (ban đêm thì giữ nguyên màu đèn), kéo giãn ảnh bị "phẳng", cân sáng cho khớp với cảnh bên cạnh. Sau đó Claude xem từng cảnh và ghi thanh chỉnh vào cột `adjust`, giống các thanh trượt trong Lightroom:
   - `exp` - độ sáng, từ -1 đến 1
   - `contrast` - độ tương phản
   - `hi` - vùng sáng, ví dụ `hi=-30` để thấy lại mây trên trời bị cháy
   - `sh` - vùng tối, ví dụ `sh=+20` để thấy rõ mặt tòa nhà bị tối
   - `temp` - ấm hơn (+) hoặc lạnh hơn (-)
   - `tint` - bớt ám xanh lá (+) hoặc ám tím (-)
   - `sat` - độ đậm màu
   - Hoặc gõ chữ: `brighter`, `darker`, `warmer`, `cooler`, `more-color`, `less-color`. Gõ `raw` để tắt phần tự sửa cho cảnh đó
2. **Một bộ màu cho cả video**, để video nhìn như cùng một câu chuyện. Bộ màu có biến thể theo thời điểm: ngày, hoàng hôn, đêm.

- `cool-deep` - Lạnh, sâu, êm. Hợp thành phố hiện đại, kính, bê tông, skyline đêm
- `humid-film` - Ấm, mờ như film. Hợp phố cổ, chợ, đường phố nhiệt đới
- `mono-noir` - Trắng đen, tương phản mạnh. Hợp chạy bộ, mưa, hình khối

- `moss` - Xanh rêu êm, trời trắng không chói. Hợp vườn, công viên ngày âm u
- `neon-dusk` - Vùng tối xanh như giờ chạng vạng, đèn neon giữ màu đậm. Hợp buổi tối nhiều đèn

## Hiệu ứng

Ghi vào cột `fx` của kịch bản, nối nhiều hiệu ứng bằng dấu `+`. Mỗi video chỉ nên dùng 4-5 hiệu ứng.

- `dissolve` - Cảnh cũ mờ dần vào cảnh mới
- `whip` - Lướt ngang nhanh, có tiếng "vút" nhẹ
- `flash` - Chớp trắng rất nhanh
- `pan` - Ảnh trượt ngang chậm thay vì zoom
- `type` - Chữ hiện từng ký tự như gõ máy. Ghi `- labels: type` ở đầu kịch bản để áp cho cả video
- `leak` - Vệt sáng ấm lướt qua khung hình
- `ramp` - Clip chạy chậm rồi vụt nhanh
- `split3: B, C` - 3 ảnh xếp dọc trong một khung, lần lượt trượt vào
- `grid: 8 ảnh` - 9 ảnh hiện thành lưới, rồi zoom thẳng vào ảnh giữa
- `burst` - Đánh dấu một chuỗi cảnh 0,5 giây cùng chủ đề

## Template

- `day-in-order` - Day N của chuyến đi: hook "DAY 01" lồng video, các khoảnh khắc theo giờ, một cảnh "thở" dài, kết bằng tên nơi và tọa độ
- `photo-dump` - 10 đến 15 ảnh, mỗi ảnh khoảng nửa giây
- `one-place` - Một nơi thật kỹ: rộng, vừa, chi tiết, chi tiết, rộng
- `run-log` - Clip chạy bộ, trắng đen, chữ nhỏ ghi km, thời gian, ngày thứ mấy
- `loop` - Cảnh cuối nối với cảnh đầu, video lặp không thấy chỗ nối

## Ví dụ

### Một dòng trong kịch bản

```input
| 2 | IMG_1621.HEIC | - | 1.25 | day | 12:17 | Changi | | IMG_1615.MOV@5 | brighter | sảnh đến |
```

```output
Ảnh 1621, hiện 1,25 giây, đẩy zoom chậm, màu ban ngày sáng hơn một chút.
Góc trên trái "12:17", góc dưới trái "CHANGI".
Tiếng lấy từ clip 1615 ở giây thứ 5.
```

## Lưu ý

- Chỉ chạy trên Mac (dùng `sips` và font hệ thống), cần `ffmpeg` và Python có Pillow, numpy, opencv
- Thư mục làm việc: `~/Downloads/clips/<tên>/`
- Bản `_preview.mp4` nhẹ để xem trên điện thoại. Bản chính dùng để đăng
- Bật **Settings → Privacy → Location Services → Camera** trên iPhone để skill tự biết địa điểm
