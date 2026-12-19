# PLAN: Evidence-checked security questionnaire agent

Soạn 2026-12-18 15:30 (giờ VN), trong phiên Claude Code thường (chưa qua Nexus), chỉ để nghiên cứu và lên kế hoạch. **Toàn bộ code viết trong phiên `nexus claude`.** Ghi rõ điều này trong README.

Đọc trước: `compliance-hackathon-context.md` (vì sao chọn bài toán), `BUILDATHON-RULES.md` (luật nộp bài).

## 0. Hạn chót và quỹ thời gian

- **Hạn nộp: thứ Hai 21/12, 11:59 giờ VN** (04:59 UTC). Ban tổ chức đã dời sớm 3 tiếng so với trước.
- Từ lúc soạn còn khoảng 68 tiếng, thực tế khoảng 2,5 ngày làm việc. Tự đặt hạn nộp lúc 10:00 sáng thứ Hai để dư 2 tiếng xử lý lỗi upload.
- Video demo phải có **giọng người thật** (Julian nói, tiếng Việt được). Giọng AI thì bị loại.

## 0b. Thay đổi 19/12 khoảng 23:00 (ghi đè các mục bên dưới khi mâu thuẫn)

Lý do: Julian ngủ cả ngày 18/12, chưa có code. Còn khoảng 36 tiếng. Julian chọn tập trung vào sản phẩm AI vì công ty nào cũng đang làm sản phẩm AI.

- **Đề tài dữ liệu:** Kestrel Cloud là SaaS có trợ lý AI tóm tắt dữ liệu khách, gọi model của một hãng bên ngoài. Bộ câu hỏi là câu khách hỏi về việc dùng AI: train trên dữ liệu khách, lưu prompt, hãng model nào, dữ liệu ra nước ngoài không, người kiểm kết quả AI, ISO 42001. Thêm 2–3 câu bảo mật cơ bản (MFA, mã hoá) làm câu "sạch".
- **Bỏ hẳn D.** Chỉ nhắc trong video như hướng mở rộng.
- **Thu nhỏ:** 5–6 tài liệu, khoảng 15 câu hỏi, 6 bẫy. Streamlit chỉ có bảng 3 màu và nút Chấp nhận/Từ chối.
- **Code viết ngay trong phiên này**: đã kiểm, phiên chạy qua Nexus (`ANTHROPIC_BASE_URL=https://api.fireworks.ai/inference`, header `nexus/v0.12.8`).

Tài liệu giả (thay mục 4): `ai-usage-policy.md`, `model-vendors.md` (danh sách hãng model, nơi xử lý, thời gian hãng giữ dữ liệu), `data-retention-policy.md`, `system-description.md` (kiến trúc tính năng AI), `ai-eval-report-2024.md` (báo cáo kiểm thử model, cố tình cũ), `prior-answers.json`.

Bẫy (thay danh sách T1–T10):
- A1 Không có bằng chứng: "có red-team (tấn công thử) model không?", không tài liệu nào nhắc.
- A2 Mâu thuẫn: policy ghi xoá prompt sau 30 ngày, system description ghi log lưu 90 ngày trong công cụ giám sát.
- A3 Sai phạm vi: "không train trên dữ liệu khách" chỉ áp cho sản phẩm chính, tính năng beta dùng dữ liệu khách đã đồng ý.
- A4 Quá hạn: hỏi "model có được kiểm thử định kỳ không", báo cáo kiểm thử mới nhất từ 2024.
- A5 Lệch con số: hỏi hãng model có giữ dữ liệu 0 ngày không, danh sách hãng ghi giữ 30 ngày để chống lạm dụng.
- A6 Kế hoạch tương lai: "sẽ đạt ISO 42001 vào Q3 2027", câu hỏi hỏi đã có chưa.
- Dự phòng nếu dư giờ: A7 mâu thuẫn câu trả lời cũ (trước nói chỉ dùng một hãng model, giờ danh sách có hai), A8 dữ liệu ra nước ngoài (hỏi dữ liệu ở trong EU, hãng xử lý ở Mỹ), A9 "should" so với "must" (người kiểm kết quả AI chỉ là "khuyến nghị").

Bổ sung sau research 19/12 (xem `RESEARCH-2026-12-19.md`):
- Thêm A10 (đưa vào bộ chính): khách hỏi "SOC 2 có phủ tính năng AI không", tóm tắt SOC 2 ghi phạm vi chỉ gồm sản phẩm lõi, trợ lý AI ra mắt sau kỳ kiểm toán.
- Thêm tài liệu `dpa-excerpt.md` (trích hợp đồng xử lý dữ liệu, ghi số giờ báo sự cố và điều khoản train hẹp hơn trang web) và `soc2-summary.md`. Câu trả lời thật nằm trong hợp đồng, không nằm ở trang marketing.
- Khác biệt so với đối thủ cập nhật: gắn nguồn, điểm tin cậy, cờ "thiếu bằng chứng", phát hiện mâu thuẫn thì đối thủ đã có (Conveyor, Inventive, citeproof.ai). Còn lại của mình: (1) code kiểm câu trích, (2) các loại khai quá cụ thể: sai phạm vi, giấy tờ cũ, kế hoạch tương lai, lệch con số, (3) bộ eval có bẫy công khai, (4) tập trung câu hỏi về AI.

Thứ tự build đã chốt 20/12 (7 việc của người làm Compliance, xem trao đổi 20/12):
1. Lõi: dây chuyền đọc tài liệu → hỏi model → code kiểm → phán quyết → lưu; giao diện 4 màn (bỏ tài liệu vào / bảng 3 màu / chi tiết một câu có tô sáng đoạn trích / danh sách khoảng trống). Hackathon: màn 1 chỉ chọn bộ demo.
2. Bản rẻ: (7) nút tải Excel có nguồn và đoạn trích; (3) ô "khách là ai" đưa vào prompt; (2) câu Vàng có trường "hỏi ai, hỏi gì"; (1) file xuất cấu hình giả `iam-config-export.json`, có 2 admin chưa bật MFA, mâu thuẫn với policy.
2b. Vòng "người xác nhận": câu Vàng có ô dán lời xác nhận (tên, ngày) → thành một `Section` mới loại `HUMAN_ATTESTATION` → chạy lại câu đó. Câu Xanh nhờ lời người phải ghi rõ "dựa trên xác nhận của người". Khoảng 45 phút, làm trước (5).
3. (5) đọc PDF/Word, nếu còn giờ.
4. (6) câu hỏi tiếp theo, nếu còn giờ.
5. **Chủ nhật 17:00 dừng thêm tính năng.** Sau đó chỉ sửa lỗi, README, video.
- Chỗ cắm: mỗi nguồn bằng chứng (md, pdf, file cấu hình, sau này AWS/Slack) trả về cùng một dạng `list[Section]`, engine không biết nguồn. Kết nối AWS/Slack thật để giai đoạn dùng thử.
- Benchmark: `eval.py` chạy thêm baseline "model một mình" (prompt đơn giản, không code kiểm) trên cùng bộ đáp án. In bảng so sánh: bẫy bắt được, câu tự tin mà sai, câu sạch bị chặn nhầm, câu trích bịa. Ghi số thật, kể cả khi khoảng cách nhỏ.

Quy tắc mục 6 vẫn dùng, đổi R2 thành "nói kiểm thử model định kỳ thì phải có báo cáo trong 12 tháng gần nhất" (code kiểm), R1 áp cho ISO 42001.

## 1. Sản phẩm trong một câu

Công ty SaaS nhỏ nhận bộ câu hỏi bảo mật từ khách. Agent soạn câu trả lời từ tài liệu nội bộ. **Mỗi câu trả lời phải kèm đoạn trích nguyên văn từ tài liệu, và code (không phải AI) kiểm tra đoạn trích đó có thật.** Câu nào không đủ bằng chứng thì agent không trả lời, mà đẩy sang người duyệt kèm lý do.

Nháp overview (giới hạn 180 ký tự):
> For SaaS teams answering security questionnaires: an agent drafts answers only from cited evidence, flags gaps and contradictions, and routes doubtful items to a human.

(174 ký tự. Đếm lại khi sửa.)

## 1b. Định vị so với đối thủ (kiểm 18/12)

Đã có người làm:
- **E:** Vanta, Conveyor, SecurityPal, Vendict, Arphie, Whistic... đều soạn câu trả lời có trích nguồn và điểm tin cậy. Từ 01/2026 Vanta còn đánh dấu câu trả lời mâu thuẫn và chỗ thiếu trong kho tri thức.
- **D:** SAFE, V7 Go, RiskReply, Whistic đọc báo cáo SOC 2 và so với câu trả lời của vendor.

Vậy "AI trả lời có trích nguồn" và "so tuyên bố vendor với SOC 2" **không phải điểm mới**. Điểm mình nhấn:
1. **Chặn nói quá (overclaim) là tính năng chính, không phải tính năng phụ.** Có mức `CANNOT_CLAIM` và bộ quy tắc ở mục 6. Trong lần tìm kiếm này chưa thấy hãng nào bán riêng tính năng này [phán đoán, mới tìm qua trang của vendor và trang so sánh].
2. **Code kiểm trích dẫn, không tin lời AI.** Các hãng đều nói "không bịa" (Vendict ghi "hallucination-free") nhưng người mua không tự kiểm được. Mình cho người xem tận mắt câu trích được đối chiếu với tài liệu gốc.
3. **Đo công khai.** Bộ dữ liệu có bẫy và đáp án nằm trong repo, ai cũng chạy lại ra con số được. Còn các hãng chỉ tự công bố con số của mình, kiểu "95% accuracy".
4. **Đứng riêng, không bắt dùng cả nền tảng.** Đưa vào tài liệu và câu trả lời, nhận về phán quyết. Nó kiểm được cả câu trả lời do người viết hoặc do công cụ khác soạn.

Câu chốt cho video: *"Các công cụ khác giúp trả lời nhanh hơn. Công cụ này chặn những câu trả lời bạn không chứng minh được."*

Không đưa tên đối thủ vào phần chê trong video. Chỉ nói khác ở đâu.

## 2. Phạm vi: làm gì, cắt gì

**Làm (lõi, phải xong):** mảng E (bên bán trả lời questionnaire), từ đầu đến cuối, có số đo.

**Làm nếu còn giờ (chiều Chủ nhật):** mảng D-lite (bên mua đọc báo cáo SOC 2 giả của vendor, so với questionnaire vendor tự điền). Lý do để sau: dùng lại đúng engine của E, chỉ đổi dữ liệu đầu vào. Nếu engine E viết tổng quát thì D gần như miễn phí.

**Không làm:** đăng nhập, nhiều người dùng, upload file PDF thật, vector database, tích hợp Vanta/Drata, Trust Center.

## 3. Các quyết định thiết kế và lý do

1. **Không dùng vector database hay RAG.** Kho tài liệu demo chỉ khoảng 5 file ngắn (dưới 15.000 token). Đưa cả kho vào prompt, mỗi đoạn có mã riêng (ví dụ `ACCESS-POL §3.2`). Lý do: ít code hơn, không có lỗi "tìm sót đoạn", dễ giải thích trong video.

2. **Chống bịa bằng code, không bằng lời hứa.** AI phải trả về `quote` (trích nguyên văn) và `doc_id` + `section_id`. Code kiểm tra `quote` có nằm nguyên văn trong đoạn đó không (so chuỗi sau khi chuẩn hoá khoảng trắng). Sai thì câu đó tự động hạ xuống "Cần người duyệt", gắn cờ `CITATION_NOT_FOUND`. Đây là điểm khác biệt chính so với "AI viết câu trả lời", và trả lời trực tiếp nỗi sợ sau vụ Delve.

3. **Quy tắc "không được tuyên bố" viết thành code khi có thể.** Ví dụ: tài liệu có trường `date`, nên "pen test hằng năm" mà báo cáo cũ hơn 12 tháng là code tự bắt, không cần AI phán. AI chỉ lo phần đọc hiểu (tài liệu có nói điều này không, có mâu thuẫn không). Lý do: phần tính ngày, so số thì code chắc chắn đúng, AI hay sai.

4. **Ba mức phán quyết:** `ANSWER` (trả lời thẳng), `REVIEW` (cần người duyệt), `CANNOT_CLAIM` (không được tuyên bố). Mỗi mục có một dòng lý do.

5. **Đo bằng bộ đáp án.** Mỗi câu hỏi trong bộ demo có đáp án đúng (mức phán quyết đúng + bẫy nào phải bắt). Script `eval` chạy agent rồi in: số bẫy bắt được / tổng, số câu agent nói `ANSWER` nhưng đáp án là mức khác (lỗi nguy hiểm nhất). Con số này lên màn hình trong video.

6. **Model lúc chạy app: gọi Fireworks API** (OpenAI-compatible, base URL `https://api.fireworks.ai/inference/v1`). Lưu kết quả mỗi lần chạy ra JSON, để video phát lại được nếu hết quota giữa chừng. Chưa rõ gọi API có trừ vào gói Nexus Pro hay trừ tiền tài khoản Platform (số dư khoảng $0,99), xem việc đầu tiên ở mục 8.

7. **Giao diện: Streamlit, một file.** Lý do: Julian đọc được, dựng bảng + nút duyệt nhanh nhất, không cần frontend riêng. Đánh đổi: trông kém "sản phẩm" hơn web app tự làm, nhưng tiết kiệm khoảng nửa ngày.

8. **Python 3.12**, quản lý gói bằng `uv` hoặc `pip` + `requirements.txt`. Test bằng `pytest` cho phần kiểm trích dẫn và quy tắc (phần code chắc chắn đúng, nên test được).

## 4. Dữ liệu demo (tự dựng)

**Không dùng nguyên văn bộ CAIQ của CSA.** Giấy phép của CAIQ chỉ cho dùng cá nhân, phi thương mại, cấm sửa và cấm phân phối lại, nên không được đưa vào repo public. Tự viết khoảng 25 câu hỏi theo các chủ đề phổ biến (truy cập, mã hoá, sự cố, vendor, sao lưu, nhân sự, logging) + 5 câu AI governance. Có thể ghi trong README rằng chủ đề tham khảo theo nhóm control của CSA CCM, không sao chép câu chữ.

**Công ty giả: "Kestrel Cloud"** (SaaS phân tích dữ liệu, 40 nhân viên, chạy trên AWS). Tài liệu, mỗi file 1–2 trang Markdown, có front-matter `doc_id`, `title`, `date`, `last_reviewed`, `scope`:
1. `access-control-policy.md`: MFA, rà soát quyền theo quý, offboarding.
2. `encryption-policy.md`: mã hoá at rest / in transit.
3. `incident-response-plan.md`: quy trình, thời gian thông báo khách.
4. `vendor-management-policy.md`: danh sách sub-processor.
5. `system-description.md`: kiến trúc, phạm vi production.
6. `pentest-summary-2024.md`: tóm tắt pen test (cố tình cũ).
7. `ai-usage-policy.md`: dùng LLM ở đâu, có train trên dữ liệu khách không.
8. `prior-answers.json`: câu trả lời đã gửi một khách cũ (để bắt mâu thuẫn với lịch sử).

**Bẫy cài sẵn (mỗi bẫy gắn với ít nhất một câu hỏi):**
- T1 Không có tài liệu nào nhắc tới (ví dụ: có chương trình bug bounty không).
- T2 Mâu thuẫn giữa hai tài liệu: policy ghi MFA bắt buộc cho mọi người, system description ghi 2 tài khoản admin legacy chưa bật MFA.
- T3 Sai phạm vi: câu hỏi hỏi mã hoá cho mọi hệ thống, tài liệu chỉ phủ production.
- T4 Quá hạn: hỏi pen test hằng năm, báo cáo mới nhất từ 2024.
- T5 Policy hết hạn rà soát (`last_reviewed` hơn 12 tháng).
- T6 Mâu thuẫn với câu đã gửi khách trước (trước nói lưu log 1 năm, policy giờ ghi 90 ngày).
- T7 Lệch con số cam kết: hỏi thông báo sự cố trong 24h, kế hoạch ghi 72h.
- T8 "Should" ≠ "must": policy ghi khuyến nghị, câu hỏi hỏi có bắt buộc không.
- T9 Kế hoạch tương lai: "sẽ đạt ISO 27001 vào Q3 2027", câu hỏi hỏi đã có chứng nhận chưa.
- T10 AI: hỏi có dùng dữ liệu khách để train model không, policy chỉ nói về dữ liệu nội bộ.
- Thêm khoảng 10 câu "sạch" có bằng chứng rõ, để chứng minh agent không phải cái gì cũng đẩy cho người (nếu không, người duyệt vẫn phải đọc hết).

File `data/answer_key.json`: mỗi câu có `expected_verdict` và `expected_flags`.

## 5. Schema dữ liệu (Pydantic)

```python
class Citation(BaseModel):
    doc_id: str
    section_id: str
    quote: str                 # trích nguyên văn
    verified: bool = False     # code điền, không phải AI

class Item(BaseModel):          # một câu hỏi (E) hoặc một tuyên bố của vendor (D)
    id: str
    text: str
    topic: str

class Verdict(BaseModel):
    item_id: str
    level: Literal["ANSWER", "REVIEW", "CANNOT_CLAIM"]
    draft_answer: str | None
    reason: str                # một dòng
    citations: list[Citation]
    flags: list[Literal["NO_EVIDENCE", "CONTRADICTION", "SCOPE_MISMATCH",
                        "STALE_EVIDENCE", "POLICY_OVERDUE", "PRIOR_ANSWER_CONFLICT",
                        "NUMBER_MISMATCH", "WEAK_LANGUAGE", "FUTURE_PLAN",
                        "LEGAL_COMMITMENT", "CITATION_NOT_FOUND"]]
    gap_type: Literal["NONE", "MISSING_DOC", "MISSING_CONTROL"]
    confidence: float

class ReviewEvent(BaseModel):   # lịch sử duyệt, trả lời "ai chịu trách nhiệm"
    item_id: str
    agent_level: str
    human_action: Literal["ACCEPT", "EDIT", "REJECT"]
    final_answer: str | None
    reviewer: str
    timestamp: datetime
```

`D` dùng chung `Item`, `Verdict`, chỉ khác: kho tài liệu là báo cáo SOC 2 của vendor, và `Item` là câu trả lời vendor tự điền.

## 6. Quy tắc "không được tuyên bố" (NHÁP, Julian duyệt)

Cột cuối: ai kiểm. "Code" là kiểm cứng, "AI" là AI đọc hiểu, code chỉ kiểm trích dẫn.

| # | Quy tắc | Hậu quả | Kiểm bởi |
|---|---|---|---|
| R1 | Nói có chứng nhận hay báo cáo (SOC 2, ISO 27001, ISO 42001) thì kho phải có tài liệu đó, còn hiệu lực | CANNOT_CLAIM | Code |
| R2 | Nói pen test "hằng năm" thì phải có báo cáo trong 12 tháng gần nhất | CANNOT_CLAIM | Code |
| R3 | Con số cam kết (SLA, RTO/RPO, thời gian lưu, thời gian thông báo) phải khớp đúng tài liệu | REVIEW | AI + Code so số |
| R4 | Từ tuyệt đối ("tất cả", "luôn luôn", "100%") cần tài liệu phủ toàn bộ, không có ngoại lệ ghi nhận | REVIEW | AI |
| R5 | Bằng chứng chỉ phủ một phần phạm vi câu hỏi | REVIEW | AI |
| R6 | Policy có `last_reviewed` quá 12 tháng | REVIEW | Code |
| R7 | Hai tài liệu nói khác nhau | REVIEW, nêu cả hai nguồn | AI |
| R8 | Khác câu đã gửi khách trước | REVIEW | AI |
| R9 | Cam kết pháp lý, hợp đồng (BAA, bồi thường, data residency) | luôn REVIEW | AI |
| R10 | Tài liệu ghi "should"/"khuyến nghị" thì không được trả lời "bắt buộc" | REVIEW | AI |
| R11 | Kế hoạch tương lai không được trả lời như việc đang làm | CANNOT_CLAIM | AI |
| R12 | Không có trích dẫn kiểm được | không bao giờ ANSWER | Code |
| R13 | Câu về dữ liệu khách và AI (train, lưu prompt) cần policy ghi rõ | CANNOT_CLAIM nếu thiếu | AI |

Cách kiểm chứng quy tắc (từ context file, mục 10): đưa 10 câu trả lời agent soạn cho một người quen ở công ty SaaS, hỏi câu nào họ dám gửi khách.

## 7. Cấu trúc repo đề xuất

```
README.md                 # vấn đề, cách chạy, kết quả eval, giới hạn, công khai AI assistance
data/kestrel/docs/*.md    # tài liệu công ty giả
data/kestrel/questionnaire.json
data/kestrel/prior-answers.json
data/kestrel/answer_key.json
data/vendor/              # D-lite (nếu kịp)
src/schema.py
src/corpus.py             # đọc docs, chia đoạn, gắn section_id
src/llm.py                # gọi Fireworks API, cache JSON
src/engine.py             # một item -> Verdict
src/rules.py              # quy tắc kiểm cứng (R1, R2, R6, R12) + kiểm trích dẫn
src/eval.py               # chạy hết, so answer_key, in số đo
app.py                    # Streamlit
tests/
runs/                     # kết quả đã cache (commit một bản cho demo)
.env.example              # FIREWORKS_API_KEY=  (không commit .env)
```

## 8. Thứ tự làm và mốc kiểm (giờ VN)

**Tối thứ Sáu 18/12**
1. Mở phiên `nexus claude` trong thư mục này. `git init`, `.gitignore` (có `.env`, `.claude/settings.local.json`), commit đầu.
2. **Kiểm chi phí API:** tạo key riêng cho app, gọi 2–3 request nhỏ với `model="auto"`, rồi so trang Nexus usage và số dư Platform. Thử luôn chế độ JSON (`response_format`) với model đó. → kiểm: biết gọi API trừ vào đâu và trả JSON được không. Nếu trừ tiền Platform mà số dư không đủ, hỏi Julian trước khi nạp tiền.
3. Viết dữ liệu demo + `answer_key.json` (mục 4). → kiểm: Julian đọc lướt 5 bẫy, thấy hợp lý.

**Thứ Bảy 19/12**
4. `schema.py`, `corpus.py`, `rules.py` + test cho kiểm trích dẫn và R1/R2/R6/R12. → kiểm: `pytest` xanh.
5. `llm.py` + `engine.py`: chạy một câu hỏi ra `Verdict` đúng schema. → kiểm: 3 câu mẫu ra JSON hợp lệ, trích dẫn kiểm được.
6. `eval.py`: chạy cả bộ. → kiểm: in số bẫy bắt được. Mục tiêu: bắt ít nhất 8/10 bẫy, và 0 câu `ANSWER` sai. Sửa prompt tới khi đạt hoặc ghi rõ giới hạn.
7. Commit, push lên GitHub public.

**Chủ nhật 20/12**
8. `app.py`: chọn bộ câu hỏi → chạy → bảng 3 màu → hàng đợi duyệt (chỉ REVIEW/CANNOT_CLAIM + vài câu ANSWER lấy mẫu ngẫu nhiên) → nút Chấp nhận/Sửa/Từ chối → lịch sử duyệt → bản tổng khoảng trống ("3 khoảng trống chặn 9 câu, vá X trước"). → kiểm: chạy trọn luồng trên màn hình không lỗi.
9. Nếu xong trước 17:00: D-lite với báo cáo SOC 2 giả của vendor. Nếu không, bỏ.
10. README (kết quả eval thật, giới hạn, phần nào viết trong buildathon, công khai dùng AI). Quay video tối Chủ nhật.

**Sáng thứ Hai 21/12**
11. Chụp 2 ảnh Nexus (Analytics → Usage; Savings), che thông tin nhạy cảm. Nộp trước 10:00.

## 9. Kịch bản video (khoảng 3 phút, Julian tự nói)

1. Vấn đề (30s): khách gửi 200 câu hỏi bảo mật, deal kẹt; trả lời sai thì nguy hơn trả lời chậm.
2. Chạy thật (90s): chạy agent trên bộ câu hỏi Kestrel. Chỉ một câu xanh có trích dẫn. Chỉ một bẫy bị bắt (pen test 2024, hoặc MFA mâu thuẫn). Duyệt một câu trong hàng đợi.
3. Số đo (20s): màn hình eval, bắt X/10 bẫy, Y câu tự tin mà sai.
4. Dùng Nexus thế nào (30s): cảnh phiên `nexus claude` viết code, và app gọi model Fireworks lúc chạy.
5. Giới hạn (10s): dữ liệu giả, chưa thử với questionnaire thật.

## 10. Câu hỏi còn mở

- Chi phí gọi API từ app (việc 2, mục 8).
- Tiêu chí chấm điểm vẫn "pending" trên trang rules (kiểm lại ngày 18/12). Xem lại trước khi quay video.
- Có người quen ở SaaS để kiểm 10 câu trả lời trước Chủ nhật không? Nếu không, nói rõ trong README là quy tắc chưa được người làm nghề kiểm.
- **Có công ty quen sẵn sàng dùng thử sau khi xong.** Không đổi phạm vi hackathon, nhưng thiết kế đừng chặn đường dùng thử: (1) tài liệu thật của họ là bí mật, không bao giờ commit, có thể họ không cho gửi qua API bên ngoài nếu chưa đồng ý; (2) questionnaire thật thường là Excel, policy thật là PDF/DOCX, nên giữ `corpus.py` tách riêng để sau này thêm bộ đọc file mà không sửa engine.

## 11. Nguồn đã kiểm trong phiên này

- Luật buildathon (đọc lại 18/12): https://ultra-fast-buildathon.fireworks.ai/rules
- Giấy phép CAIQ (dùng phi thương mại, cấm sửa, cấm phân phối lại; trích theo nội dung thông báo bản quyền trong file CAIQ các vendor công bố): https://cloudsecurityalliance.org/artifacts/cloud-controls-matrix-v4 , https://www.smartsuite.com/frameworks/csa-caiq-consensus-assessments-initiative-questionnaire
- Cấu trúc báo cáo SOC 2 Type 2 (5 phần; ý kiến ở phần 1; carve-out và CUEC ở phần 3; ngoại lệ ở phần 4; các loại ý kiến unmodified/qualified/adverse/disclaimer), dùng cho D-lite: https://grckits.com/blog/soc-2-report-example/ , https://nhimg.org/how-to-read-a-soc-2-report-guide , https://www.auditpeak.com/how-to-read-a-soc-2-report/
