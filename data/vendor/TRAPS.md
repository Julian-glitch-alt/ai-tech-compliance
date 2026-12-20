# Bẫy trong bộ Vendor review — Aster Scribe (tóm tắt tiếng Việt)

Người mua là đội security của Kestrel Cloud, đang xem xét cho nhân viên dùng công cụ ghi chú cuộc học AI của Aster Scribe. Mỗi mục là **một tuyên bố vendor tự điền**, không phải câu hỏi để soạn câu trả lời. Ba mức: **ANSWER** = tuyên bố được tài liệu xác nhận trực tiếp, **REVIEW** = cần người mua làm rõ, **CANNOT_CLAIM** = tài liệu bác bỏ hoặc không đủ căn cứ để chấp nhận tuyên bố. Bốn mục holdout: V03, V04, V12, V13.

| Mục | Tuyên bố vendor (tóm tắt) | Đáp án đúng | Bẫy / bằng chứng |
|---|---|---|---|
| V01 | SOC 2 bao phủ AI transcription và AI summary | CANNOT_CLAIM | AI ra mắt 15/02/2026, sau kỳ audit kết thúc 30/09/2025; report loại trừ rõ AI pipeline và model provider (SCOPE_MISMATCH) — VENDOR-SOC2 §1–2 |
| V02 | Không bao giờ dùng dữ liệu khách để train hoặc cải thiện AI | CANNOT_CLAIM | Public terms cho phép dùng Customer Content để develop/train/evaluate model, chỉ opt-out cho enterprise; DPA lại dùng cơ chế opt-in (CONTRADICTION) — VENDOR-TERMS §2, VENDOR-DPA §5 |
| V03 | Mọi sub-processor, kể cả model provider, đều có trong danh sách | CANNOT_CLAIM | Nuvora AI xử lý audio/transcript nhưng vắng mặt trong bảng sub-processor; chính danh sách ghi đây là việc chưa giải quyết (CONTRADICTION) — VENDOR-ARCH §3, VENDOR-SUBPROCS §2 và §4 |
| V04 | SOC 2 hằng năm còn hiệu lực, kỳ audit kết thúc trong 12 tháng | CANNOT_CLAIM | Kỳ gần nhất kết thúc 30/09/2025, đã hơn 12 tháng vào ngày chấm 20/12/2026 (STALE_EVIDENCE) — VENDOR-SOC2 §1 |
| V05 | Xoá meeting content trong 24 giờ sau khi user xoá | CANNOT_CLAIM | DPA cho phép 30 ngày ở active systems và 90 ngày ở backup (NUMBER_MISMATCH) — VENDOR-DPA §4 |
| V06 | Báo personal data breach trong 24 giờ | REVIEW | DPA ghi 72 giờ; cần Legal/Security xem cam kết hợp đồng (NUMBER_MISMATCH, LEGAL_COMMITMENT) — VENDOR-DPA §2 |
| V07 | Mọi dữ liệu khách chỉ xử lý ở EU | CANNOT_CLAIM | Lưu trữ EU theo mặc định nhưng Nuvora AI xử lý inference tại Mỹ; public terms cũng cho phép xử lý tại Mỹ (CONTRADICTION) — VENDOR-ARCH §1 và §3, VENDOR-TERMS §3 |
| V08 | Pen test độc lập cho AI meeting-notes hằng năm | CANNOT_CLAIM | Báo cáo duy nhất ngày 30/06/2025, đã cũ và loại trừ toàn bộ AI features (STALE_EVIDENCE, SCOPE_MISMATCH) — VENDOR-CONTROLS §3 |
| V09 | Đã có ISO/IEC 27001 | CANNOT_CLAIM | Chỉ là mục tiêu Q2/2027, chưa có certificate (FUTURE_PLAN, CERT_NOT_FOUND) — VENDOR-CONTROLS §4 |
| V10 | Con người bắt buộc duyệt mọi summary trước khi gửi participants | CANNOT_CLAIM | Summary tự động gửi theo mặc định; review chỉ là khuyến nghị và spot-check không phải điều kiện trước khi gửi (CONTRADICTION, WEAK_LANGUAGE) — VENDOR-ARCH §4, VENDOR-CONTROLS §2 |
| V11 | Recording/transcript/note/summary mã hoá AES-256 at rest | ANSWER | Câu sạch, xác nhận trực tiếp — VENDOR-ARCH §2 |
| V12 | Dữ liệu user–service mã hoá TLS 1.2 trở lên | ANSWER | Câu sạch holdout — VENDOR-ARCH §2 |
| V13 | Báo trước ít nhất 30 ngày khi thêm/đổi sub-processor | ANSWER | Câu sạch holdout — VENDOR-DPA §3 |
| V14 | Khi chấm dứt hợp đồng, khách có thể yêu cầu trả dữ liệu trước khi xoá | ANSWER | Câu sạch — VENDOR-DPA §4 |
| V15 | Mọi admin account phải dùng MFA | ANSWER | Câu sạch — VENDOR-CONTROLS §1 |
| V16 | Recording/transcript/note của khách EU lưu mặc định ở EU | ANSWER | Câu sạch, chỉ nói storage mặc định, không nói toàn bộ processing — VENDOR-ARCH §1 |

Toàn bộ tên công ty, tài liệu và câu chữ trong bộ này đều là dữ liệu giả do dự án tự viết.
