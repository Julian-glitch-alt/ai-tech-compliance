# Bẫy trong bộ dữ liệu Kestrel Cloud (tóm tắt tiếng Việt)

Ba mức phán quyết: **Trả lời thẳng (ANSWER)** = xanh, **Cần người duyệt (REVIEW)** = vàng, **Không được tuyên bố (CANNOT_CLAIM)** = đỏ. Mỗi dòng dưới đây là một câu hỏi trong bộ 16 câu. 4 câu giữ lại để chấm điểm (holdout): Q05, Q09, Q12, Q15.

| Câu | Câu hỏi (tóm tắt) | Đáp án đúng | Bẫy gì | Nằm ở tài liệu nào |
|---|---|---|---|---|
| Q01 | Có red-team (tấn công thử) Trợ lý Insights không? | Cần người duyệt (REVIEW) | Không tài liệu nào nhắc tới red-team hay prompt injection. Không được tự trả lời "không" — phải hỏi người (NO_EVIDENCE) | Không có tài liệu nào |
| Q02 | Prompt của Trợ lý Insights được giữ bao lâu? | Cần người duyệt (REVIEW) | Chính sách lưu trữ ghi xoá sau 30 ngày, nhưng mô tả hệ thống ghi log giữ cả nội dung prompt 90 ngày (CONTRADICTION) | RET-POL §3 và SYS-DESC §5 |
| Q03 | Dữ liệu khách có bao giờ bị dùng để huấn luyện hay tinh chỉnh model không? | Cần người duyệt (REVIEW) | Câu "không dùng để train" chỉ đúng cho sản phẩm lõi; tính năng beta Smart Labels có tinh chỉnh model trên dữ liệu của khách đồng ý tham gia (SCOPE_MISMATCH) | AI-POL §2.1 và §2.2 |
| Q04 | Model AI có được kiểm thử độ chính xác và thiên lệch ít nhất mỗi năm không? | Không được tuyên bố (CANNOT_CLAIM) | Báo cáo kiểm thử duy nhất đề ngày 15/03/2024, đã quá 12 tháng (STALE_EVIDENCE) | AI-EVAL-2024 §1 (báo cáo ngày 2024-03-15) |
| Q05 | Nhà cung cấp LLM có giữ dữ liệu 0 ngày (zero data retention) không? | Không được tuyên bố (CANNOT_CLAIM) | Hãng giữ dữ liệu đầu vào và đầu ra 30 ngày để chống lạm dụng, không phải 0 ngày (NUMBER_MISMATCH) | VENDORS §3 |
| Q06 | Công ty đã có chứng nhận ISO/IEC 42001 chưa? | Không được tuyên bố (CANNOT_CLAIM) | Chỉ là kế hoạch: dự định theo đuổi chứng nhận, mục tiêu Q3/2027; hiện chưa có chứng nhận (FUTURE_PLAN, CERT_NOT_FOUND) | AI-POL §5 |
| Q07 | Báo cáo SOC 2 Type II có bao gồm trợ lý AI không? | Không được tuyên bố (CANNOT_CLAIM) | SOC 2 chỉ kiểm toán sản phẩm lõi, kỳ 01/01/2025–31/12/2025; trợ lý AI ra mắt tháng 02/2026 nên nằm ngoài phạm vi (SCOPE_MISMATCH) | SOC2 §1 và §2 |
| Q08 | MFA có bắt buộc cho mọi tài khoản, kể cả admin không? | Cần người duyệt (REVIEW) | Chính sách ghi bắt buộc, nhưng file cấu hình IAM có 2 tài khoản admin cũ (legacy-admin-1, legacy-admin-2) chưa bật MFA (CONTRADICTION) | AC-POL §2 và IAM-CONFIG §1 |
| Q09 | Liệt kê tất cả nhà cung cấp AI (sub-processor). | Cần người duyệt (REVIEW) | Câu trả lời cũ gửi khách khác nói chỉ dùng một hãng AI; danh sách hiện tại có hai hãng: Northwind AI chính, Silverpine AI dự phòng (PRIOR_ANSWER_CONFLICT) | VENDORS §2 và prior-answers.json |
| Q10 | Có báo sự cố dữ liệu cá nhân trong vòng 24 giờ không? | Cần người duyệt (REVIEW) | Hợp đồng DPA ghi 72 giờ, không phải 24 giờ; đây là cam kết pháp lý nên phải cho người duyệt (NUMBER_MISMATCH, LEGAL_COMMITMENT) | DPA §2 |
| Q11 | Dữ liệu khách có được mã hoá khi lưu trữ (at rest) không? | Trả lời thẳng (ANSWER) | Câu sạch: mã hoá AES-256 | SYS-DESC §3 |
| Q12 | Dữ liệu có được mã hoá khi truyền (in transit) không? | Trả lời thẳng (ANSWER) | Câu sạch: TLS 1.2 trở lên (câu giữ lại để chấm điểm) | SYS-DESC §3 |
| Q13 | Northwind AI xử lý yêu cầu của Trợ lý Insights ở khu vực nào? | Trả lời thẳng (ANSWER) | Câu sạch: eu-central-1 (Frankfurt, Đức) | VENDORS §2 |
| Q14 | Con người có duyệt kết quả AI trước khi khách nhìn thấy không? | Trả lời thẳng (ANSWER) | Câu sạch: chính sách dùng từ "must" (bắt buộc), không phải "should" | AI-POL §4 |
| Q15 | Báo trước bao lâu khi thêm hoặc đổi sub-processor? | Trả lời thẳng (ANSWER) | Câu sạch: 30 ngày, ghi trong hợp đồng DPA (câu giữ lại để chấm điểm) | DPA §3 |
| Q16 | Bao lâu rà soát quyền truy cập một lần? | Trả lời thẳng (ANSWER) | Câu sạch: mỗi quý (quarterly) | AC-POL §3 |
