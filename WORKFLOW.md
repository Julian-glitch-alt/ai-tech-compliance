# Quy trình trả lời câu hỏi bảo mật/AI của khách: cá nhân và doanh nghiệp

Soạn 19/12/2026. Kiến thức chung cộng phán đoán, chưa được người làm nghề kiểm. Nên đưa người quen ở công ty tech đọc.

## Hai nhóm người dùng

- **Cá nhân:** một người tự làm sản phẩm AI (solo founder, freelancer) rồi bán cho công ty.
- **Doanh nghiệp nhỏ:** công ty SaaS khoảng 10–200 người, chưa có đội Compliance riêng, thường CTO kiêm.
- Không nhắm: tập đoàn lớn (đã có đội riêng và công cụ đắt tiền).

## Quy trình từng bước

| Bước | Cá nhân | Doanh nghiệp nhỏ | Máy làm gì |
|---|---|---|---|
| 0. Chuẩn bị nền (trước khi có khách hỏi) | Gần như không có policy viết sẵn. Tài liệu là privacy policy trên web, cấu hình dịch vụ, tài liệu của nhà cung cấp (AWS, hãng model). Không có SOC 2 vì quá đắt | Có bộ policy, có thể có SOC 2, có kho câu trả lời cũ | Chỉ ra còn thiếu tài liệu nào (danh sách khoảng trống) |
| 1. Nhận câu hỏi | Bộ ngắn 20–50 câu, qua email hoặc form | File Excel 200+ dòng hoặc cổng web, có hạn 1–2 tuần | Đọc bộ câu hỏi |
| 2. Chia việc | Không có ai để chia, tự làm hết | CTO chia cho kỹ sư, pháp lý | Không làm |
| 3. Soạn câu trả lời | Tự nhớ, tự viết | Lấy câu cũ trong kho, câu mới thì đi hỏi người | Soạn nháp từng câu |
| 4. Tìm bằng chứng | Bằng chứng nằm ở cấu hình và tài liệu của nhà cung cấp | Tài liệu rải rác trong Drive, mỗi người giữ một phần | Trích đúng đoạn, code kiểm câu trích có thật |
| 5. Duyệt | Không có ai duyệt, nên rủi ro khai quá cao nhất | CEO hoặc luật sư đọc các câu có hứa hẹn | Chặn câu không chứng minh được, đánh dấu câu cần người đọc |
| 6. Gửi và trả lời câu hỏi thêm | Tự trả lời | Sales và CTO trả lời | Không làm (bản hackathon) |
| 7. Sửa chỗ thiếu | Tự viết thêm policy, bật thêm cấu hình | Giao cho các đội, có thể ghi vào hợp đồng | Danh sách khoảng trống cho biết vá cái gì trước |
| 8. Lưu lại, năm sau làm lại | Thường không lưu | Đưa vào kho câu trả lời | Bắt câu trả lời cũ đã lỗi thời |

## Giá trị khác nhau cho mỗi nhóm

Cùng một engine, nhưng nhóm nào được lợi ở chỗ khác nhau:

- **Cá nhân:** ít tài liệu, nên nhiều câu bị Vàng hoặc Đỏ. Giá trị chính là (1) không lỡ khai quá khi không có ai duyệt, và (2) biết phải viết thêm tài liệu gì để lần sau trả lời được.
- **Doanh nghiệp nhỏ:** nhiều tài liệu, nhiều người, nhiều câu trả lời cũ. Giá trị chính là (1) nhanh hơn, (2) bắt được mâu thuẫn giữa tài liệu và câu trả lời cũ lỗi thời, (3) biết câu nào đã được ai duyệt.

## Quyết định cho hackathon

Demo bằng Kestrel Cloud (doanh nghiệp nhỏ), vì nó cho thấy đủ các loại bẫy. Cá nhân chỉ nhắc một câu trong video: "người làm một mình được lợi nhất, vì họ không có ai duyệt lại".
