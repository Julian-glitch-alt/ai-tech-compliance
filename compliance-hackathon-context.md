# Context dự án hackathon: Compliance cho Tech Company (lát cắt E + D)

Ngày soạn: 2026-12-18. Chủ dự án: Julian Pham.
File này là context để Claude Code bắt đầu nghiên cứu và dựng dự án. Đọc hết trước khi làm gì.

Quy ước nhãn trong file:
- **[Nguồn]**: có nguồn ở mục 12. Phần lớn số liệu đến từ hãng bán giải pháp compliance hoặc hãng tuyển dụng, họ có động cơ thổi phồng nỗi đau. Coi là chỉ báo, không phải thống kê.
- **[Phán đoán]**: suy luận hoặc đề xuất của Claude khi nghiên cứu, chưa kiểm chứng. Cần kiểm lại trước khi dựa vào.
- **[Kiến thức chung]**: hiểu biết nền về Compliance, chưa gắn với nguồn cụ thể.

## 0. Cách làm việc với Julian

- Trả lời bằng tiếng Việt, giữ nguyên thuật ngữ kỹ thuật tiếng Anh.
- Nói kết luận trước, lý do sau. Ngôn ngữ đơn giản, không khen, không rào đón.
- Khi có chỗ chưa kiểm chứng, nói rõ một dòng, rồi đưa khuyến nghị gắn nhãn "phán đoán" kèm cách kiểm chứng.
- Mọi lời phê bình phải đi kèm cách sửa cụ thể.
- Julian không tự viết code, AI viết toàn bộ. Anh muốn hiểu kết quả chứ không chỉ điều phối. Với mỗi quyết định thiết kế, giải thích ngắn lý do.
- Julian chưa quen Compliance. Giải thích thuật ngữ khi dùng lần đầu.

## 1. Ràng buộc

- Hackathon cuối tháng 12/2026. Chưa biết số ngày còn lại, tên hackathon, hay hình thức nộp (video hay demo trực tiếp). Đây là câu hỏi mở (mục 11).
- Làm một mình. Thời gian ngắn, nên chỉ chọn việc cụ thể, không mở rộng.
- Julian chỉ tiếp cận được các công ty tech (cùng ngành, nhiều người quen). Ngành khác cần quan hệ rộng hơn.
- Ý đồ sản phẩm: AI làm hết, kể cả việc khó. Người chỉ làm hai việc: kiểm kết quả và quyết định chiến lược. Không cần thay người hoàn toàn.

## 2. Quyết định đã chốt

**Chọn E + D.** Đây là hai đầu của cùng một đường ống, trong bảng phân mảng ở mục 6.
- **E, Chứng minh với khách hàng (bên bán):** công ty tech nhận bộ câu hỏi bảo mật của khách (security questionnaire, DDQ), phải trả lời có bằng chứng.
- **D, Đánh giá vendor (bên mua):** công ty tech đánh giá nhà cung cấp của mình bằng cách đọc questionnaire, báo cáo SOC 2 / ISO 27001 và điều khoản hợp đồng của họ.

Lý do chọn [Phán đoán, dựa trên mục 4 và 5]: hai mảng này đang có nút thắt thật (review bảo mật làm trễ deal và dự án), cùng dùng một bài toán lõi (kiểm tra tuyên bố có bằng chứng đỡ không), đầu vào là tài liệu và văn bản nên agent làm được mà không cần tích hợp hệ thống, và dựng được dữ liệu giả để demo.

## 3. Compliance là gì, tóm gọn

[Kiến thức chung] Compliance giúp công ty chứng minh với khách hàng, nhà nước và kiểm toán viên rằng mình làm đúng điều đã cam kết. Một chuỗi lặp lại ở mọi mảng: **yêu cầu → control → bằng chứng → chứng minh với bên ngoài.**

Ví dụ: công ty SaaS muốn bán cho tập đoàn lớn. Tập đoàn gửi questionnaire 200 câu và đòi báo cáo SOC 2. Không có thì không ký hợp đồng. Người làm Compliance xác định khách đòi gì (yêu cầu), công ty làm gì (control, ví dụ bắt buộc MFA, mã hoá dữ liệu), và gom giấy tờ, log, ảnh chụp cấu hình chứng minh nó chạy thật (bằng chứng).

Doanh nghiệp cần vì: bán được hợp đồng lớn, giữ quyền hoạt động (giấy phép, tránh phạt, đối tác không cắt), có hồ sơ khi có sự cố, qua audit nhanh hơn, và có hồ sơ cho gọi vốn hoặc M&A.

Lưu ý: IAM, Security Operations, IT Operations là việc của đội kỹ thuật, nơi control thực sự chạy và sinh ra bằng chứng. Người Compliance đứng giữa, đòi bằng chứng từ họ, và đưa kết quả cho khách, regulator, auditor [Phán đoán].

## 4. Vấn đề của mảng E (bên bán)

**Nỗi đau.** Khách enterprise gửi questionnaire dài và đòi SOC 2. Công ty nhỏ thường chưa có người chuyên trách, nên CTO hoặc founder tự làm.

Số liệu [Nguồn, thường từ vendor]:
- Lần đầu trả lời questionnaire ở SaaS nhỏ mất 2–3 tuần làm bán thời gian, qua nhiều người. Lần hai chỉ vài ngày nếu giữ câu trả lời. Reviewer đòi bằng chứng cho khoảng 1/5 số câu. Chậm không phải ở việc viết câu trả lời mà ở việc tìm tài liệu, ảnh chụp hay chứng nhận để chứng minh (Complydog).
- Một nguồn trích Forrester: 86% giao dịch B2B bị đình trệ khi mua, và security review là nút thắt cuối chính (UpGuard).
- Khoảng 6 giờ cho một questionnaire (Cyberbase, vendor).
- Nhân sự bán hàng mất hàng chục giờ mỗi tháng cho việc đuổi chuyên gia và đối chiếu các câu trả lời cũ mâu thuẫn nhau (UpGuard).
- Questionnaire đang dịch chuyển lên sớm hơn trong chu kỳ bán, thành bước pre-sales (SecurityPal 2026).
- Một báo cáo benchmark cho thấy các nhóm dành 1–5 giờ và nhóm dành hơn 50 giờ cho security review đều kêu những nỗi đau tương tự (Conveyor). [Phán đoán] Nỗi đau không chỉ là tốn giờ mà còn là độ tin cậy của câu trả lời. Demo phải chứng minh độ chính xác, không chỉ tốc độ.
- Chi phí SOC 2 tham khảo: Type 1 mất 4–12 tuần, $5.000–25.000; Type 2 mất 6–12 tháng, $20.000–50.000+ (Promise.legal). Tổng chi phí năm đầu cho công ty seed đến Series A khoảng $30.000–110.000 (Comp). Các nguồn lệch nhau khá nhiều.
- Một founder kể SOC 2 tốn $47.200 và ba deal đang kẹt ở security review đã chốt trong một tháng sau khi có báo cáo, tổng ACV khoảng $180.000. Đây là câu chuyện đơn lẻ.
- Phần lớn control của SOC 2 trùng với ISO 27001 nên chuẩn thứ hai rẻ hơn nhiều (SureCloud).

**Nỗi sợ.** Deal kẹt ở security review. Trả lời sai hoặc khẳng định thứ không chứng minh được, rồi bị phát hiện sau hợp đồng. Control chỉ có trên giấy.

Bài học về niềm tin [Nguồn: nhắc lại từ lần research trước, URL không còn trong context, tìm lại bằng "Delve SOC 2 allegations TechCrunch"]: vụ Delve năm 2026 (bị cáo buộc làm hàng loạt báo cáo SOC 2 gần giống nhau, Delve phủ nhận) làm khách nghi ngờ compliance tự động. Agent của dự án phải chứng minh được mình không bịa.

## 5. Vấn đề của mảng D (bên mua)

Số liệu:
- Một khảo sát của EMA (qua Protegrity) cho thấy 82,9% tổ chức từng bị trễ dự án AI trước khi lên production vì review bảo mật hoặc compliance [Nguồn].
- Thị trường TPRM: ước tính các hãng nghiên cứu lệch nhau nhiều, từ khoảng $5,1 tỷ (Bosson) đến $9,7 tỷ (GMI) cho năm 2025, QYR ước $8,5 tỷ. Đừng dùng con số cụ thể. Phần dịch vụ được dự báo tăng nhanh nhất, 14,67% mỗi năm (Mordor) [Nguồn]. [Phán đoán] Công ty vẫn trả tiền cho sức người làm việc này, và agent nhắm đúng chỗ đó.
- Whistic survey: 50% công ty dành hơn 20 giờ mỗi tuần để đánh giá vendor [Nguồn: từ lần research trước, URL không còn trong context].

**Tin tuyển dụng minh hoạ (đã đọc đầy đủ):** Cyera, GRC Analyst, Tier 1 Third Party Risk (https://www.indeed.com/viewjob?jk=a88386e05caa5ac8), yêu cầu 1–3 năm kinh nghiệm. Việc gồm:
- Triage yêu cầu vendor mới và gán mức rủi ro theo mức truy cập dữ liệu và mức quan trọng.
- Làm review tuyến đầu cho vendor rủi ro thấp và trung bình: questionnaire, báo cáo SOC 2 và ISO 27001, điều khoản bảo mật trong hợp đồng.
- Chuẩn bị review vendor rủi ro cao cho người senior bằng cách gom bằng chứng và cảnh báo sớm.
- Làm việc với AI agent về đọc tài liệu, phân tích questionnaire và cảnh báo giám sát: người viết prompt, kiểm đầu ra với tài liệu gốc và chịu trách nhiệm quyết định rủi ro cuối cùng.
- Theo dõi phát hiện đến khi khắc phục xong, giữ nền tảng TPRM và risk register chính xác, giải thích rủi ro cho Procurement, Legal, Security bằng ngôn ngữ dễ hiểu.
- Yêu cầu: biết đọc báo cáo audit và nhận ra điểm quan trọng, biết đầu ra AI phải được kiểm chứng.

Ý nghĩa: ở công ty này agent đã đọc, còn người giữ hai thứ là kiểm chứng và chịu trách nhiệm. Đó đúng là mô hình mà Julian muốn.

## 6. Bản đồ công việc Compliance cho Tech Company (A–J)

Dấu ★ là việc xuất hiện trong tin hoặc danh sách tuyển dụng đã thấy. Việc không có ★ là kiến thức chung. Một công ty nhỏ có thể có một người làm nhiều mảng, công ty lớn tách thành nhiều vai, mỗi vai giữ một mảng.

**A. Dựng chương trình:** 1 Xác định luật và chuẩn áp dụng. 2 Xác định phạm vi. 3 Gap assessment. 4 Bộ control chung và ánh xạ nhiều chuẩn ★. 5 Viết và cập nhật policy. 6 Giao chủ sở hữu control. 7 Chọn và cấu hình công cụ GRC (Vanta, Drata) ★. 8 Đào tạo nhân viên.

**B. Vận hành liên tục:** 9 Thu thập bằng chứng từ hệ thống ★. 10 Giám sát control, phát hiện control hỏng. 11 Rà soát quyền truy cập định kỳ ★. 12 Kiểm tra khi nhân viên vào và ra. 13 Bằng chứng quản lý thay đổi. 14 Theo dõi lỗ hổng, vá theo SLA, pen test. 15 Quản lý ngoại lệ chính sách và chấp nhận rủi ro. 16 Xử lý sự cố và thông báo vi phạm. 17 Kiểm thử BCP/DR.

**C. Rủi ro:** 18 Đánh giá rủi ro và risk register ★. 19 Theo dõi khắc phục đến khi đóng ★. 20 Báo cáo rủi ro cho lãnh đạo, Board ★.

**D. Vendor (bên thứ ba) — MẢNG ĐÃ CHỌN:** 21 Phân loại vendor theo mức rủi ro ★. 22 Đánh giá vendor: questionnaire, báo cáo SOC 2/ISO của họ, điều khoản hợp đồng ★. 23 Giám sát vendor liên tục và đánh giá lại hằng năm ★. 24 Quản lý sub-processor và DPA. 25 Đánh giá rủi ro vendor AI.

**E. Chứng minh với khách hàng — MẢNG ĐÃ CHỌN:** 26 Trả lời security questionnaire và DDQ ★. 27 Trả lời phần bảo mật, compliance của RFP ★. 28 Duy trì Trust Center và chia sẻ tài liệu theo NDA ★. 29 Duy trì thư viện câu trả lời chuẩn. 30 Kiểm tra tuyên bố bên ngoài (marketing, sales) có bằng chứng đỡ lưng ★. 31 Đàm phán điều khoản bảo mật, BAA ★. 32 Hỗ trợ khách tự audit công ty. 33 Giải trình với khách sau sự cố.

**F. Audit và chứng nhận:** 34 Chọn auditor, lên lịch. 35 Chuẩn bị gói bằng chứng cho audit ★. 36 Trả lời danh sách yêu cầu của auditor. 37 Viết mô tả hệ thống và control narrative. 38 Xử lý phát hiện audit. 39 Duy trì chứng nhận hằng năm. 40 Audit nội bộ.

**G. Quyền riêng tư:** 41 Kiểm kê dữ liệu và RoPA ★. 42 DPIA/PIA. 43 Xử lý DSAR ★. 44 Consent, cookie. 45 Privacy review sản phẩm. 46 Chuyển dữ liệu xuyên biên giới. 47 Privacy notice. 48 Lưu giữ và xoá dữ liệu. 49 Vai trò DPO ★.

**H. Luật mới, AI và nền tảng:** 50 Theo dõi thay đổi luật ★. 51 Kiểm kê hệ thống AI, phân loại rủi ro (EU AI Act) ★. 52 Quản trị AI: ISO 42001, NIST AI RMF ★. 53 Luật nền tảng: DSA, Online Safety ★. 54 Chính sách app store, cloud, mạng thanh toán. 55 Giấy phép mã nguồn mở, SBOM. 56 Export control, sanctions. 57 Accessibility.

**I. Fintech và crypto:** 58 KYC/KYB. 59 Giám sát giao dịch, xử lý alert ★. 60 Soạn SAR ★. 61 Chỉnh rule ★. 62 Travel Rule, báo cáo regulator, giấy phép.

**J. Quản trị chung:** 63 KPI chương trình. 64 Làm việc với luật sư và regulator ★. 65 Lưu hồ sơ, legal hold, eDiscovery. 66 Đạo đức kinh doanh, chống hối lộ. 67 Due diligence khi gọi vốn hoặc M&A.

## 7. Vì sao chọn E + D: xếp hạng nhu cầu

[Phán đoán] Mảng cần nhất hiện nay là E và D. Mảng tăng nhanh nhất là H (AI governance). B và F có nhu cầu lớn nhưng đã đông công cụ nhất. Chưa có dữ liệu trực tiếp đếm tin tuyển dụng theo mảng, các chỉ báo dưới đây là gián tiếp.

- **H:** các tổ chức đang lập vai mới về AI governance, model risk, responsible AI (Michael Page). 78% CISO coi GenAI là rủi ro bảo mật, tăng từ 60% năm trước (Proofpoint, qua Kiteworks). Khảo sát Schellman: 74% nói có thể qua audit AI nhưng chỉ 27% coi governance đã trưởng thành hoàn toàn (qua Kiteworks). Khoảng cách "nói là làm" và "có bằng chứng" đúng là thứ agent nhắm tới. Mặt trái: luật còn đổi, nhiều việc cần diễn giải luật mới.
- **B + F:** thị trường GRC software trên $6,5 tỷ năm 2025 (Verdantix). Vanta ước khoảng $400 triệu ARR (Sacra, từ lần research trước). Đã đông, khó thắng.
- **G:** ổn định. Ở Anh, data privacy đứng thứ hai trong các mảng pháp lý dự định tuyển, sau risk management (Robert Half, ngành pháp lý Anh, không riêng tech).
- **Xu hướng chung:** AI làm giảm tuyển một số vai vận hành lặp lại, nhưng tăng cầu cho vai giám sát, governance và chịu trách nhiệm trước regulator (Robert Walters, thị trường Anh, tài chính). Khớp với mô hình người chỉ kiểm và quyết chiến lược.
- Malt: hơn một nửa dự án cybersecurity trên nền tảng freelance liên quan GRC, GRC là kỹ năng được tìm nhiều nhất.

**Việc rẻ, nên làm:** thêm khoảng 5 câu hỏi về AI (ISO 42001, NIST AI RMF) vào bộ questionnaire demo để chạm cả mảng H.

## 8. Thiết kế agent đề xuất [Phán đoán]

**Ý chính:** E và D là hai chế độ của cùng một engine kiểm tra tuyên bố với bằng chứng.
- **Answer mode (E):** tuyên bố của chúng ta → kiểm với bằng chứng của chúng ta.
- **Review mode (D):** tuyên bố của vendor → kiểm với bằng chứng vendor cung cấp.

**Engine dùng chung gồm các việc:**
1. Tách câu hỏi hoặc tuyên bố, gắn chủ đề (kiểm soát truy cập, mã hoá, ứng phó sự cố, nhà cung cấp phụ...).
2. Tìm bằng chứng trong kho tài liệu, lấy đúng đoạn liên quan.
3. Soạn câu trả lời hoặc nhận định kèm trích nguồn (file, trang, đoạn). Không có bằng chứng thì ghi "chưa có bằng chứng", không bịa.
4. Phân loại mỗi mục thành 3 mức, kèm một dòng lý do:
   - Trả lời thẳng: bằng chứng rõ và khớp.
   - Cần người duyệt: bằng chứng mơ hồ, tài liệu mâu thuẫn, hoặc liên quan cam kết pháp lý.
   - Không được tuyên bố: tài liệu không chứng minh được (ví dụ khách hỏi có pen test hằng năm mà không có báo cáo).
5. **Việc khó 1, đánh giá bằng chứng có thật sự đủ:** đúng phạm vi (báo cáo SOC 2 chỉ phủ hệ thống production, khách hỏi cả hệ thống nội bộ), đúng thời gian (pen test 2023 không chứng minh "hằng năm"), còn hiệu lực không (policy lỗi thời).
6. **Việc khó 2, phát hiện mâu thuẫn:** giữa hai tài liệu, hoặc giữa câu trả lời mới và câu đã gửi khách trước đó.
7. **Việc khó 3, phân loại khoảng trống:** công ty có làm nhưng chưa ghi lại (bổ sung tài liệu), hay chưa làm (phải triển khai control). Soạn nháp hướng khắc phục.

**Màn hình người duyệt:** chỉ hiện mục agent không chắc, kèm câu trả lời, nguồn, mức tin cậy, lý do. Người bấm chấp nhận, sửa hoặc từ chối. Lấy mẫu ngẫu nhiên vài mục agent "tự tin" để người kiểm lại, đo xem agent tự tin mà sai bao nhiêu. Hệ thống lưu lịch sử: agent đề xuất gì, người chấp nhận gì, để trả lời câu hỏi "ai chịu trách nhiệm khi sai".

**Người quyết chiến lược:** bản tổng do agent soạn, ví dụ "5 khoảng trống chặn 40% câu hỏi, vá 2 cái đầu gỡ được nhiều nhất". Người chốt: chấp nhận rủi ro nào, trả lời "chưa có" thật thà hay cam kết lộ trình, vá gì trước.

**Phần riêng của D (D-lite):** triage mức rủi ro đề xuất cho vendor mới; đọc báo cáo SOC 2 của vendor và rút ra các điểm chính (loại báo cáo Type I hay II, kỳ báo cáo, loại ý kiến, phạm vi hệ thống, tiêu chí trust service được phủ, ngoại lệ nêu trong phần kiểm thử, nhà cung cấp phụ được tách riêng khỏi phạm vi, các control mà khách hàng của vendor phải tự đảm bảo) [Kiến thức chung, cần kiểm lại với báo cáo mẫu]; so các tuyên bố trong questionnaire của vendor với báo cáo để tìm sai lệch; soạn bản nhận định rủi ro bằng ngôn ngữ dễ hiểu. Người quyết định rủi ro cuối cùng.

**Dòng cắt nếu thiếu thời gian (thứ tự cắt, từ cuối lên):**
1. Soạn nháp hướng khắc phục (cuối việc khó 3), giữ phần phân loại loại khoảng trống.
2. Phần D, giữ E nguyên vẹn nếu buộc phải chọn.
3. Việc khó 2 (mâu thuẫn). Việc 1 và 2 giữ vì dễ demo nhất với dữ liệu bẫy.

## 9. Dữ liệu demo và cách đo

Không có tài liệu thật của công ty nào, nên tự dựng:
- **E:** một công ty giả với khoảng 5 tài liệu ngắn (policy truy cập, mã hoá, ứng phó sự cố, quản lý vendor, mô tả hệ thống) và 20–30 câu hỏi. Tôi nghĩ bộ CAIQ của Cloud Security Alliance tải được công khai, cần kiểm lại [Phán đoán].
- **D:** một vendor giả với báo cáo SOC 2 giả (có ý kiến, phạm vi, ngoại lệ, carve-out) và questionnaire của họ. Chưa kiểm tra có báo cáo SOC 2 mẫu công khai để dùng không; nếu không có thì tự viết báo cáo giả có cấu trúc giống thật.
- **Bẫy cài sẵn:** câu mà tài liệu không nhắc tới; câu hai tài liệu mâu thuẫn (policy ghi MFA bắt buộc, mô tả hệ thống ghi admin cũ chưa bật); bằng chứng sai phạm vi; bằng chứng quá hạn; tuyên bố trong questionnaire của vendor mâu thuẫn với báo cáo SOC 2.
- **Số đo:** bao nhiêu bẫy agent bắt được, bao nhiêu lọt; trong số câu agent tự tin, bao nhiêu sai khi người kiểm mẫu.
- Thêm khoảng 5 câu hỏi về AI governance.

## 10. Rủi ro và cách xử lý

- **Ba việc khó là chỗ AI dễ sai nhất, và sai trông rất thuyết phục.** Cách xử lý: dữ liệu bẫy có đáp án đúng, đo tỉ lệ bắt bẫy, lấy mẫu kiểm.
- **Nếu người kiểm phải đọc cả 200 câu thì "chỉ kiểm" cũng nặng ngang làm lại.** Cách xử lý: hàng đợi chỉ hiện mục không chắc, kèm lý do và nguồn để kiểm trong vài giây.
- **Mức "không được tuyên bố" là chỗ Julian ít kinh nghiệm nhất.** Cách xử lý: viết 10–15 quy tắc rõ (khẳng định có chứng nhận, audit hay pen test thì phải có báo cáo; con số cam kết như SLA hay thời gian lưu giữ phải khớp tài liệu). Đưa 10 câu trả lời cho một người quen ở công ty SaaS xem câu nào dám gửi khách.
- **Tuyên bố "agent làm đủ nhanh" dễ bị coi là một tính năng.** Công ty tự dùng agent được (mục 4 và 5). Điểm khác biệt phải là kiểm chứng và dẫn nguồn, không phải sinh văn bản. [Phán đoán]
- **Ai chịu trách nhiệm khi sai:** người duyệt ký; hệ thống lưu lịch sử đề xuất và chấp nhận.
- **Số liệu thị trường và nỗi đau chủ yếu từ vendor.** Cách xử lý: kiểm chứng bằng ba câu hỏi cho người quen (mục 11).

## 11. Việc đầu tiên cho Claude Code và câu hỏi mở

**Câu hỏi mở cho Julian (chưa biết):**
1. Hackathon còn bao nhiêu ngày, nộp bằng video hay demo trực tiếp? Quyết định có làm màn hình duyệt và phần D không.
2. Người quen ở công ty B2B SaaS hay ứng dụng tiêu dùng? (Nhu cầu E và D chủ yếu ở B2B SaaS.)
3. Hackathon có track Compliance riêng không, tiêu chí chấm là gì?

**Ba câu hỏi kiểm chứng với người quen ở SaaS:** lần gần nhất bị khách hỏi bảo mật là khi nào, ai trả lời, mất mấy ngày; phần nào mất lâu nhất; có câu nào họ ngại trả lời không. Xin xem một questionnaire đã điền (đã che thông tin).

**Việc nghiên cứu đề xuất cho Claude Code, theo thứ tự:**
1. Tìm bộ questionnaire công khai (CAIQ, SIG Lite, bộ mẫu khác) và xác nhận giấy phép sử dụng.
2. Tìm báo cáo SOC 2 mẫu công khai hoặc cấu trúc chuẩn để dựng báo cáo giả.
3. Thiết kế schema dữ liệu: Claim, Evidence, Verdict (mức 1/2/3), Reason, Citation (tài liệu, trang, đoạn), Flags (phạm vi, kỳ, hết hạn, mâu thuẫn), GapType (thiếu bằng chứng hay thiếu control).
4. Viết 10–15 quy tắc cho mức "không được tuyên bố", đưa cho Julian duyệt.
5. Dựng bộ dữ liệu demo cùng đáp án đúng, rồi dựng pipeline tối thiểu (tách câu hỏi, tìm bằng chứng, trả lời có trích nguồn, phân loại) và đo trên bộ bẫy.
6. Chỉ sau đó mới thêm các việc khó và phần D, theo dòng cắt ở mục 8.

## 12. Nguồn

Tin tuyển dụng đã đọc đầy đủ:
- Cyera, GRC Analyst: https://www.indeed.com/viewjob?jk=a88386e05caa5ac8
- Aevius Labs, Head of Security & Compliance: https://www.indeed.com/viewjob?jk=df6017396ce5a665 (công việc "future opportunity", lương $150–240K; Vanta, BAA, security review của khách)
- Onebrief, Senior GRC Platform Architect: https://www.indeed.com/viewjob?jk=6988630045f4b08c
- Rocket Money, Senior Analyst Fraud and AML: https://www.indeed.com/viewjob?jk=5d32d1c67d4b91a0
- Đã đọc ở lần research trước, URL không còn trong context, tìm lại theo tiêu đề: OpenAI GRC Program Manager, Product and Customer Trust (questionnaire, Trust Center, quyết định câu nào trả lời thẳng, cần duyệt, không được tuyên bố); OpenAI Compliance Program Manager, Regulatory Compliance; A-LIGN Senior GRC Engineer; Muck Rack Senior Compliance Automation Engineer; DISCO Compliance Engineer; Ivo GRC Analyst; Rover Privacy Systems Analyst; Persona Associate Privacy Analyst; Anthropic AI Compliance Officer, Dublin.

Số liệu và báo cáo:
- Complydog, thời gian trả lời questionnaire: https://complydog.com/blog/how-long-does-a-security-questionnaire-take
- UpGuard, Forrester 86%: https://www.upguard.com/blog/what-is-sales-enablement
- UpGuard, đuổi chuyên gia và đối chiếu câu trả lời cũ: https://www.upguard.com/blog/stop-chasing-your-team-for-security-questionnaire-answers
- Conveyor benchmark: https://www.conveyor.com/landing-page/b2b-saas-customer-trust-benchmark-report
- Cyberbase, khoảng 6 giờ: https://www.cyberbase.ai/blog/security-questionnaire-automation
- Sprinto: https://sprinto.com/blog/security-questionnaires-for-startups/
- SecurityPal, questionnaire thành pre-sales: https://www.securitypalhq.com/blog/security-questionnaires-are-now-pre-sales
- Promise.legal, chi phí và thời gian SOC 2: https://promise.legal/guides/soc2-roadmap
- Comp, chi phí năm đầu: https://trycomp.ai/soc-2-before-series-a
- Founder kể $47.200: https://dev.to/robertatkinson3570/soc-2-cost-us-47k-here-59bf
- SureCloud, SOC 2 và ISO 27001 trùng control: https://www.surecloud.com/blog-hub/soc-2-for-startups
- EMA/Protegrity, 82,9%: https://securitybrief.co.uk/story/enterprise-ai-deployments-slowed-by-security-reviews
- TPRM: Bosson https://www.marketresearch.com/Bosson-Research-v4252/Global-Party-Risk-Management-Platform-43828618 ; GMI https://www.gminsights.com/industry-analysis/third-party-risk-management-market ; QYR https://www.qyresearch.com/reports/5808075/third-party-risk-management-software ; Mordor https://www.mordorintelligence.com/industry-reports/third-party-risk-management-market
- GRC software, Verdantix: https://www.verdantix.com/insights/report/market-size-and-forecast--governance--risk---compliance-software-2025-2031-global
- Michael Page: https://www.michaelpage.co.uk/salary-guides/corporate-governance-risk-compliance
- Robert Walters: https://www.robertwalters.co.uk/insights/hiring-advice/blog/regulatory-compliance-market-update.html
- Robert Half UK: https://roberthalf.com/gb/en/insights/research/risk-and-compliance-exploring-new-roles-salaries-demand
- Malt: https://securitybrief.co.uk/story/ai-drives-demand-for-cybersecurity-compliance-experts
- Schellman qua Kiteworks: https://kiteworks.com/cybersecurity-risk-management/ai-compliance-decision-making-shift
- Proofpoint qua Kiteworks: https://www.kiteworks.com/?p=251671
