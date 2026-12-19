# Kịch bản video demo (khoảng 3:00, Julian tự nói tiếng Việt)

Luật bắt buộc: giọng người thật (giọng AI là bị loại), nêu vấn đề, chạy trên màn hình với input thật, chỉ ra một cách dùng Nexus cụ thể.
Lời nói dưới đây là gợi ý, không cần đọc thuộc từng chữ. Nói chậm, rõ; mỗi cảnh nói được ý chính là đủ.
Nếu giao diện web đổi sau khi thiết kế lại, giữ nguyên thứ tự màn: Start → Results → chi tiết Q08 → terminal → benchmark → Nexus.

## Kịch bản từng cảnh

| Thời gian | Trên màn hình / bấm gì | Nói gì |
|---|---|---|
| 0:00–0:12 | Trang chủ `index.html`, phần đầu trang. | "Trước khi ký hợp đồng, khách hàng lớn gửi cho công ty phần mềm hàng trăm câu hỏi bảo mật. Câu nguy hiểm nhất không phải câu bỏ trống, mà là câu trả lời 'Có' mà mình không chứng minh được." |
| 0:12–0:32 | Vẫn trang chủ, cuộn chậm xuống (hoặc để yên). | "Ví dụ một quán cơm. Công ty 2.000 người muốn đặt cơm hằng ngày, nên hỏi: quán có giữ thịt dưới 5 độ không? Chủ quán lật sổ nhiệt độ. Sổ ghi 4 độ thì nói Có, và chỉ đúng dòng đó. Sổ ghi 8 độ, hoặc không ghi gì, thì không được nói Có. Compliance chính là vậy: giữ lời hứa, và chứng minh được là mình đã giữ." |
| 0:32–0:47 | Cuộn tới phần "Four steps" (4 bước). | "Công ty phần mềm cũng vậy, chỉ thay thịt bằng dữ liệu khách hàng. Evidence Check làm thế này: AI soạn câu trả lời từ tài liệu nội bộ, nhưng bắt buộc trích nguyên văn. Sau đó code, không phải AI, kiểm từng câu trích có thật không, rồi chặn những câu nói quá." |
| 0:47–1:00 | Mở `app.html#/start`. Chỉ vào bộ dữ liệu Kestrel Cloud và ô "Who is asking" (EU bank). Bấm **Run check**, chờ chuyển sang Results. | "Đây là công ty giả tên Kestrel Cloud: 10 nguồn tài liệu, 16 câu hỏi về bảo mật và AI, 10 câu có bẫy. Màn này phát lại một lần chạy thật đã ghi sẵn, để khỏi phải chờ. Lát nữa tôi sẽ chạy trực tiếp." |
| 1:00–1:10 | Màn Results: chỉ 3 ô Supported 5 / Needs review 7 / Can't claim 4. Chỉ dòng Q06 ISO 42001. | "Kết quả có ba màu. Xanh là gửi được. Vàng là người phải quyết. Đỏ là không được tuyên bố. Ví dụ câu ISO 42001: tài liệu chỉ ghi là kế hoạch, nhắm quý 3 năm 2027, nên không được nói là đã có." |
| 1:10–1:50 | Bấm vào Q08 "Is MFA enforced for all accounts…". Lần lượt chỉ: nhãn Needs review → cột Sources, câu tô sáng ở AC-POL §2 → huy hiệu "Verified by code" → hai dòng `legacy-admin-1`, `legacy-admin-2` ở IAM-CONFIG → AI draft bị gạch → hộp "Before this can be sent: Security lead". | "Câu này: MFA, tức đăng nhập hai lớp, có bắt buộc cho mọi tài khoản không. Chính sách ghi nguyên văn: 'MFA is required for all Kestrel Cloud accounts, including administrator accounts.' Nếu chỉ đọc chính sách thì sẽ trả lời Có. Nhưng file xuất cấu hình thật có hai tài khoản admin cũ đang tắt MFA. Hai câu trích này đều được code đối chiếu từng chữ với tài liệu gốc, nên mới có nhãn 'Verified by code'. Vì sổ sách và thực tế mâu thuẫn, câu này không được gửi đi; app ghi rõ phải hỏi trưởng bảo mật và hỏi câu gì." |
| 1:50–2:10 | Terminal (đã chuẩn bị sẵn, xem checklist). Dán lệnh "chạy trực tiếp" bên dưới, Enter. Cắt đoạn chờ khi dựng (để chữ nhỏ "đã cắt đoạn chờ"). Chỉ vào `level: CANNOT_CLAIM`, `flags`, `verified: true`. | "Giờ chạy trực tiếp với input thật: tôi tải file chính sách AI lên API của app và hỏi 'Có chứng nhận ISO 42001 chưa?'. App gọi model DeepSeek trên Fireworks… Kết quả: không được tuyên bố. Câu trích được code kiểm là có thật, và code cũng thấy không có giấy chứng nhận nào trong tài liệu." |
| 2:10–2:32 | Trang chủ, phần Benchmark. Sau đó mở `runs/cross-model-20261219T194356Z.md`, bảng "Harness effect per model". | "Tôi đo bằng benchmark. Lỗi nguy hiểm là khi một câu bẫy bị đánh dấu 'gửi luôn được' mà không qua người duyệt. Cho model trả lời một mình: DeepSeek trung bình 7 lỗi nguy hiểm trên 10 bẫy, GLM khoảng 5, MiniMax khoảng 5. Qua hệ thống này: cả ba còn 0. Đổi lại nó chặn nhầm khoảng một câu sạch. Bộ test còn nhỏ, 16 câu và dữ liệu do AI viết, nên đây là tín hiệu định hướng, chưa phải kết luận chắc chắn." |
| 2:32–2:52 | Terminal: `nexus claude usage`, chọn phiên của dự án này, nhấn Tab mở khung agents. Rồi chuyển sang tab Nexus dashboard (Analytics → Usage). Rồi VS Code mở `src/llm.py`, dòng 18–19. | "Phần Nexus. Toàn bộ code được viết bằng Claude Code chạy qua Nexus, chế độ Nexus Auto. Đây là bảng usage của phiên làm dự án: phiên chính lên kế hoạch, còn các subagent viết code chạy DeepSeek V4.1 Flash, tất cả đi qua Nexus. Đây là dashboard Nexus với token theo từng model. Và chính app này khi chạy cũng gọi DeepSeek V4.1 Flash trên Fireworks, ở dòng này." |
| 2:52–3:00 | Quay lại màn Results hoặc trang chủ. | "Giới hạn: bản này mới đọc file tài liệu, chưa nối trực tiếp vào AWS hay Google Workspace. Các công cụ khác giúp trả lời nhanh hơn. Công cụ này chặn những câu trả lời bạn không chứng minh được." |

Ghi chú về độ trung thực (đừng nói quá):
- Lỗi nguy hiểm của model một mình nghĩa là nó đánh dấu "gửi luôn", không phải lúc nào nó cũng viết sai nội dung. Đừng nói "model một mình nói dối là có ISO 42001".
- Màn Run check trên web là phát lại lần chạy đã ghi. Lần gọi model thật là cảnh terminal.
- Cảnh Nexus chỉ nói đúng những gì bảng usage và dashboard hiện ra. Nếu bảng không hiện DeepSeek cho subagent, bỏ câu đó.

## Lệnh chạy trực tiếp (cảnh 1:50)

Chạy trong thư mục dự án, sau khi đã bật API (xem checklist). Lệnh không chứa key; API tự đọc key từ `.env`.

```bash
curl -s -X POST http://127.0.0.1:8001/api/check/files \
  -F documents=@data/kestrel/docs/ai-usage-policy.md \
  --form-string 'questions=Are you ISO/IEC 42001 certified?' \
  | jq '.items[0] | {level, flags, reason, citations: [.citations[] | {doc_id, section_id, verified, quote}], usage: .usage}'
```

Cần thấy: `"level": "CANNOT_CLAIM"`, flags có `CERT_NOT_FOUND` (và thường có `FUTURE_PLAN`), mọi citation `"verified": true`, trích từ `AI-POL §5`.
Lưu ý cache: app lưu kết quả theo nội dung câu hỏi. Quay lại lần hai với đúng câu đó thì kết quả trả về ngay từ cache, không gọi model. Mỗi lần quay lại, đổi chữ một chút (ví dụ `Do you hold ISO/IEC 42001 certification?`) để đó vẫn là lần gọi model thật.

## Recording checklist

Trước khi quay (khoảng 20 phút):
1. Terminal 1, chạy web: `source .venv/bin/activate && python -m http.server -d web 8000`.
2. Terminal 2, chạy API: `source .venv/bin/activate && uvicorn src.api:app --port 8001`. Kiểm: `curl -s http://127.0.0.1:8001/api/health`.
3. Chạy thử lệnh "chạy trực tiếp" một lần với câu hỏi khác (ví dụ `Is ISO/IEC 42001 certification in place today?`) để chắc API, key và mạng đều chạy. Lúc quay thì dùng câu chính, để đó là lần gọi model mới.
4. Chạy thử `nexus claude usage` một lần, tìm sẵn phiên của dự án này và xem khung agents (Tab) có hiện DeepSeek không.
5. Đăng nhập sẵn Nexus dashboard trong một tab, mở sẵn Analytics → Usage.
6. Bấm thử Run check một lần, rồi tải lại trang về `#/start` để lúc quay nút còn nguyên.

Cửa sổ và tab mở sẵn, theo thứ tự cảnh:
- Trình duyệt: tab 1 `http://localhost:8000/` (trang chủ), tab 2 `http://localhost:8000/app.html#/start`, tab 3 Nexus dashboard.
- Terminal sạch (gõ `clear`), chữ to (Ctrl+Shift+= vài lần), có sẵn lệnh curl trong một file nháp để dán.
- VS Code: chỉ mở `src/llm.py` và `runs/cross-model-20261219T194356Z.md` (bật Markdown preview). Đóng mọi tab khác.

Hiển thị:
- Trình duyệt zoom 125% (Ctrl +) để chữ đọc được trên video 1080p. Ẩn thanh bookmark (Ctrl+Shift+B). Toàn màn hình (F11) khi quay web.
- Bật chế độ Không làm phiền, tắt thông báo Discord, Zalo, email.
- Quay 1920×1080. Cuộn chậm, rê chuột chỉ vào chỗ đang nói.

Không để lộ bí mật trên màn hình:
- Không mở `.env`, không mở thư mục `~/.nexus/` (có `key-storage.json`, `minted-key.json`), không chạy `env`, `printenv`, `echo $FIREWORKS_API_KEY`, `nexus status`, `nexus auto`.
- Trong VS Code, đóng `.env` nếu đang mở, và thu gọn cây thư mục để tên `.env` không nổi bật.
- Nexus dashboard: không quay trang Settings / API keys, trang thanh toán, email tài khoản. Nếu email hiện ở góc, che khi dựng.
- Lệnh `history` hoặc phím mũi tên lên trong terminal có thể hiện lệnh cũ chứa key: dùng terminal mới, không bấm mũi tên lên.
- Xem lại toàn bộ video một lượt trước khi nộp, tìm chuỗi bắt đầu bằng `fw_` hoặc `sk-`.

Dựng video:
- Chỉ cắt đoạn chờ model ở cảnh terminal, và để chữ "đã cắt đoạn chờ" cho minh bạch. Không cắt ghép kết quả.
- Tổng thời lượng 2:50–3:10 là ổn. Nếu dài, rút bớt cảnh 1:00–1:10 (bỏ câu ISO trên bảng kết quả, vì cảnh terminal đã có).
