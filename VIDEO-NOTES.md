# Ghi chú cách giải thích trong video

Mục đích: giám khảo không rành Compliance vẫn hiểu sản phẩm trong khoảng 30 giây đầu. Dùng ví dụ quán ăn, rồi mới chuyển sang công ty phần mềm.

## 1. Compliance là gì (1 câu)

Compliance là làm cho công ty giữ đúng lời hứa, và chứng minh được là mình đã giữ.

## 2. Ví dụ quán ăn

1. Biết luật: nhà nước bắt quán giữ vệ sinh, thực phẩm có nguồn gốc.
2. Đặt quy định: rửa tay trước khi nấu, thịt để tủ lạnh dưới 5 độ.
3. Bắt mọi người làm theo.
4. Giữ giấy tờ: sổ ghi nhiệt độ tủ lạnh, hoá đơn mua thịt.
5. Chứng minh khi có người hỏi: đưa sổ và hoá đơn ra.

Công ty phần mềm y như vậy, chỉ thay "vệ sinh thực phẩm" bằng "bảo vệ dữ liệu khách hàng".

## 3. Vì sao công ty cần

Một công ty 2.000 người muốn đặt cơm trưa hằng ngày ở quán. Trước khi ký, họ hỏi quán có giấy vệ sinh không, thịt mua ở đâu. Quán không trả lời được thì họ chọn quán khác, vì nếu nhân viên của họ bị ngộ độc thì chính họ cũng bị liên luỵ.

Công ty phần mềm cũng vậy. Ngân hàng muốn dùng phần mềm thì phải giao dữ liệu khách của ngân hàng cho công ty đó giữ. Vì vậy ngân hàng gửi vài trăm câu hỏi bảo mật trước khi ký.

Ba rủi ro nếu làm không tốt:
- Mất deal: trả lời chậm thì deal bị treo hàng tuần.
- Bị phạt: luật dữ liệu phạt nặng khi lộ dữ liệu hoặc báo sự cố trễ.
- Bị kiện vì nói sai: ghi "Có, mọi tài khoản đều bật MFA" để chốt deal, sau này bị hack qua đúng tài khoản chưa bật, thì thành khai gian trong hợp đồng.

Hai cái khổ khi làm:
- Tốn thời gian: ở công ty nhỏ, người lục tài liệu trả lời thường là CTO hoặc founder.
- Dễ trả lời sai: vội thì copy câu cũ, hoặc ghi "Có" dù sự thật chỉ là "gần như có".

## 4. Sản phẩm làm gì (nói bằng ví dụ quán ăn)

Khách hỏi "quán có giữ thịt dưới 5 độ không?". AI lật sổ ra tìm.
- Thấy dòng ghi chép: trả lời "Có" và chỉ đúng dòng đó.
- Sổ không ghi, hoặc ghi 8 độ: AI không được nói "Có", mà báo cho chủ quán tự quyết.

E: quán mình bị khách hỏi. D: mình đi hỏi lại nhà cung cấp thịt (hướng mở rộng, bản này chưa làm).

## 5. Câu chốt

"Các công cụ khác giúp trả lời nhanh hơn. Công cụ này chặn những câu trả lời bạn không chứng minh được."
