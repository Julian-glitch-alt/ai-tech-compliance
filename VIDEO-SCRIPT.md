# Kịch bản video demo (khoảng 3:00, Julian tự nói tiếng Việt)

Luật bắt buộc: giọng người thật (giọng AI là bị loại), nêu vấn đề, chạy trên màn hình với input thật, chỉ ra một cách dùng Nexus cụ thể.
Lời nói dưới đây là gợi ý, không cần đọc thuộc từng chữ. Nói chậm, rõ; mỗi cảnh nói được ý chính là đủ.

Mạch câu chuyện: vấn đề → ví dụ quán cơm → một cái bẫy trên dữ liệu mẫu → chạy trực tiếp trên tài liệu mới → người xác nhận rồi kiểm lại → benchmark → Nexus → kết.

## Kịch bản từng cảnh

| Thời gian | Trên màn hình / bấm gì | Nói gì |
|---|---|---|
| 0:00–0:12 | Trang chủ, phần đầu trang. | "Trước khi ký hợp đồng, khách hàng lớn gửi cho công ty phần mềm hàng trăm câu hỏi bảo mật. Câu nguy hiểm nhất không phải câu bỏ trống, mà là câu trả lời 'Có' mà mình không chứng minh được." |
| 0:12–0:30 | Vẫn trang chủ, cuộn chậm. | "Ví dụ một quán cơm. Công ty 2.000 người muốn đặt cơm, nên hỏi: quán có giữ thịt dưới 5 độ không? Chủ quán lật sổ nhiệt độ. Sổ ghi 4 độ thì nói Có, và chỉ đúng dòng đó. Sổ ghi 8 độ, hoặc không ghi gì, thì không được nói Có. Compliance là vậy: giữ lời hứa, và chứng minh được." |
| 0:30–0:42 | Cuộn tới phần 4 bước. | "Công ty phần mềm cũng vậy, chỉ thay thịt bằng dữ liệu khách hàng. Evidence Check cho AI soạn câu trả lời, nhưng bắt buộc trích nguyên văn tài liệu. Rồi code, không phải AI, kiểm từng câu trích có thật không và chặn câu nói quá." |
| 0:42–1:15 | Tab 2: bộ mẫu Kestrel đã mở sẵn ở màn Results (3 ô 5 / 7 / 4). Bấm Q08 "Is MFA enforced…". Chỉ lần lượt: Needs review → câu tô sáng ở AC-POL §2 → huy hiệu "Verified by code" → hai dòng `legacy-admin-1`, `legacy-admin-2` ở IAM-CONFIG → hộp "Before this can be sent: Security lead". | "Đây là công ty mẫu Kestrel Cloud, 16 câu hỏi, 10 câu có bẫy, kết quả đã ghi sẵn. Câu này hỏi MFA, tức đăng nhập hai lớp, có bắt buộc cho mọi tài khoản không. Chính sách ghi: bắt buộc cho mọi tài khoản, kể cả admin. Nhưng file cấu hình thật có hai admin cũ đang tắt MFA. Cả hai câu trích được code đối chiếu từng chữ. Sổ sách và thực tế mâu thuẫn, nên câu này bị giữ lại, và app ghi rõ phải hỏi trưởng bảo mật câu gì." |
| 1:15–1:50 | Tab 3: màn Start, đã chọn "Your documents", thấy chấm xanh "Live API online". Kéo 2 file chuẩn bị sẵn vào ô Documents, chọn ngày cho từng file. Dán 3 câu hỏi. Ô "Who is asking": `US healthcare buyer, vendor security review`. Bấm **Run live check**. Khi dựng, cắt đoạn chờ (nút có đồng hồ đếm giây, để lại 1–2 giây cho người xem thấy). Màn Results: 1 xanh, 1 vàng, 1 đỏ. Chỉ dòng SOC 2 "Can't claim". | "Giờ chạy trực tiếp trên tài liệu mới của một công ty khác: một file chính sách bảo mật và một file trạng thái kiểm toán, cộng ba câu hỏi. App gửi lên API, gọi model DeepSeek trên Fireworks, rồi code kiểm. Kết quả: mã hoá dữ liệu thì gửi được. Câu SOC 2 thì đỏ: tài liệu ghi chưa có báo cáo, mới chỉ lên kế hoạch, nên không được nói là có." |
| 1:50–2:15 | Bấm câu vàng "Do you run an annual third-party penetration test?". Chỉ câu trích "should arrange security testing… from time to time" và cờ WEAK_LANGUAGE. Mở "Got an answer from Security lead? Record it and re-check", dán lời xác nhận, tên, ngày, bấm **Re-check**. Cắt đoạn chờ. Chỉ hộp "Needs review → Supported" và dòng "This result rests on the word of …". | "Câu này vàng vì chính sách chỉ ghi 'nên kiểm thử thỉnh thoảng', không phải 'mỗi năm'. Giả sử trưởng bảo mật trả lời: có, năm nào cũng thuê bên ngoài kiểm thử. Tôi ghi lời xác nhận đó, có tên và ngày, rồi kiểm lại. Giờ câu này thành xanh, nhưng app nói rõ: kết quả dựa trên lời của người này, không phải tài liệu. Ai chịu trách nhiệm thì ghi rõ người đó." |
| 2:15–2:35 | Trang chủ, phần Benchmark. Rồi VS Code: `runs/cross-model-20261219T194356Z.md` (Markdown preview), bảng "Harness effect per model". | "Lỗi nguy hiểm là khi một câu bẫy bị đánh dấu 'gửi luôn được' mà không qua người duyệt. Model trả lời một mình: DeepSeek trung bình 7 lỗi trên 10 bẫy, GLM và MiniMax khoảng 5. Qua hệ thống này: cả ba còn 0, đổi lại chặn nhầm khoảng một câu sạch. Bộ test còn nhỏ, 16 câu, dữ liệu do AI viết, nên đây là tín hiệu định hướng, chưa phải kết luận chắc chắn." |
| 2:35–2:52 | Terminal: `nexus claude usage`, chọn phiên của dự án này, nhấn Tab mở khung agents. Rồi tab Nexus dashboard (Analytics → Usage). Rồi VS Code `src/llm.py`, dòng 18–19. | "Phần Nexus. Toàn bộ code được viết bằng Claude Code chạy qua Nexus, chế độ Nexus Auto. Đây là bảng usage của phiên làm dự án: phiên chính lên kế hoạch, các subagent viết code chạy DeepSeek V4.1 Flash, tất cả đi qua Nexus. Đây là dashboard Nexus, token theo từng model. Và chính app khi chạy cũng gọi DeepSeek V4.1 Flash trên Fireworks, ở dòng này." |
| 2:52–3:00 | Quay lại màn Results của lần chạy trực tiếp. | "Giới hạn: bản này mới đọc file tài liệu, chưa nối thẳng vào AWS hay Google Workspace. Các công cụ khác giúp trả lời nhanh hơn. Công cụ này chặn những câu trả lời bạn không chứng minh được." |

Ghi chú về độ trung thực (đừng nói quá):
- Lỗi nguy hiểm của model một mình nghĩa là nó đánh dấu "gửi luôn", không phải lúc nào nó cũng viết sai nội dung. Đừng nói "model một mình nói dối là có ISO 42001".
- Bộ Kestrel là kết quả đã ghi sẵn; nói rõ như vậy. Lần gọi model thật là cảnh 1:15 và 1:50.
- Model có thể ra kết quả hơi khác lần chạy thử. Nói theo đúng cái đang hiện trên màn hình, không đọc thuộc lời ở trên nếu màn hình khác.
- Cảnh Nexus chỉ nói đúng những gì bảng usage và dashboard hiện ra. Nếu bảng không hiện DeepSeek cho subagent, bỏ câu đó.

## Hai file input (tạo trước, để ngoài repo, ví dụ `~/demo-input/`)

`security-policy.md` (chọn ngày 2026-09-01 khi tải lên):

```markdown
# Northpeak Information Security Policy

## 1. Encryption
All customer data is encrypted at rest with AES-256 and in transit with TLS 1.2 or higher.

## 2. Testing
The Security team should arrange security testing of the platform from time to time.
```

`audit-status.txt` (chọn ngày 2026-03-15 khi tải lên):

```text
Northpeak audit status
No SOC 2 Type II report has been issued. The SOC 2 Type II audit is planned for Q1 2027.
```

Ba câu hỏi (dán vào ô Questions, mỗi dòng một câu):

```text
Is customer data encrypted at rest?
Do you run an annual third-party penetration test?
Do you have a SOC 2 Type II report?
```

Lời xác nhận (dán khi re-check): `Yes. Northpeak runs an annual third-party penetration test. The most recent test was performed by Halberd Security in October 2026 and the report is available under NDA.` Confirmed by: `Dana Whitfield, Head of Security`. Ngày: 2026-12-18.
Tất cả là tên giả, không dùng tên người thật hay tài liệu thật của công ty nào.

Lưu ý cache: app lưu kết quả theo nội dung. Quay lại lần hai với đúng file và đúng câu thì kết quả trả về ngay, không gọi model. Mỗi lần quay lại, đổi một chữ trong câu hỏi hoặc lời xác nhận để đó vẫn là lần gọi model thật.

## Recording checklist

Trước khi quay (khoảng 20 phút):
1. Terminal 1, chạy API: `.venv/bin/uvicorn src.api:app --port 8000`. Kiểm: `curl -s http://localhost:8000/api/health`. (Nếu dùng bản Modal thì bỏ bước này, dùng URL Modal.)
2. Terminal 2, chạy web ở cổng khác: `.venv/bin/python -m http.server -d web 5500`.
3. Mở `http://localhost:5500/app.html?api=http://localhost:8000` (hoặc `?api=<URL Modal>`), chọn "Your documents", phải thấy chấm xanh "Live API online".
4. Chạy thử trọn cảnh 1:15 và 1:50 một lần với câu hỏi đổi chữ, để chắc API, key và mạng chạy, và biết model trả gì. Một lần chạy mất vài giây đến vài chục giây; re-check cũng vậy.
5. Chạy thử `nexus claude usage`, tìm sẵn phiên của dự án này, xem khung agents (Tab) có hiện DeepSeek không.
6. Đăng nhập sẵn Nexus dashboard trong một tab, mở sẵn Analytics → Usage.

Cửa sổ và tab mở sẵn, theo thứ tự cảnh:
- Trình duyệt: tab 1 `http://localhost:5500/` (trang chủ); tab 2 bộ Kestrel ở `app.html#/results`; tab 3 `app.html?api=...` ở màn Start, đã chọn "Your documents", ô Questions đang trống; tab 4 Nexus dashboard.
- Trình quản lý file mở sẵn `~/demo-input/` cạnh trình duyệt để kéo thả. Một file nháp chứa sẵn 3 câu hỏi và lời xác nhận để dán, khỏi gõ.
- Terminal sạch (`clear`), chữ to (Ctrl+Shift+= vài lần).
- VS Code: chỉ mở `src/llm.py` và `runs/cross-model-20261219T194356Z.md` (Markdown preview). Đóng mọi tab khác.

Hiển thị:
- Trình duyệt zoom 125% để chữ đọc được ở 1080p. Ẩn thanh bookmark (Ctrl+Shift+B). Toàn màn hình (F11) khi quay web.
- Bật Không làm phiền, tắt thông báo Discord, Zalo, email.
- Quay 1920×1080. Cuộn chậm, rê chuột chỉ vào chỗ đang nói.

Không để lộ bí mật trên màn hình:
- Không mở `.env`, không mở `~/.nexus/` (có `key-storage.json`, `minted-key.json`), không chạy `env`, `printenv`, `echo $FIREWORKS_API_KEY`, `nexus status`, `nexus auto`.
- Không quay terminal đang chạy uvicorn nếu log có in gì nhạy cảm; để terminal đó ở màn hình khác hoặc thu nhỏ.
- VS Code: đóng `.env` nếu đang mở, thu gọn cây thư mục.
- Nexus dashboard: không quay Settings / API keys, trang thanh toán, email tài khoản. Nếu email hiện ở góc, che khi dựng.
- Dùng terminal mới, không bấm mũi tên lên (lịch sử có thể chứa lệnh cũ có key).
- Xem lại cả video trước khi nộp, tìm chuỗi bắt đầu bằng `fw_` hoặc `sk-`.

Dựng video:
- Chỉ cắt đoạn chờ model (cảnh 1:15 và 1:50), để chữ nhỏ "đã cắt đoạn chờ" cho minh bạch. Không cắt ghép kết quả.
- Tổng 2:50–3:10 là ổn. Nếu dài, rút cảnh Kestrel (0:42) còn 20 giây: chỉ chỉ câu trích chính sách và hai dòng admin.
