# LLM-Generated Multi-Level Adversarial Attacks on Vietnamese Hate Speech Detection

*Tấn công đối kháng đa cấp độ bằng LLM đối với phát hiện ngôn từ thù ghét tiếng Việt*

> Cập nhật 10/12/2026. Đã hoàn tất baseline, attack validation/test, ba phiếu human review cho toàn pool và đánh giá chuyển giao. Cấu hình được chọn trên validation rồi khóa trước test. Test có 5.142 đường gây flip; ngưỡng 2/3 giữ 1.039 đường, 1.003 cặp nguồn–biến thể từ 113 nguồn và loại 22 nguồn sai nhãn theo đa số. Đã xuất dataset cùng nguồn gốc từng đường; các nhãn vẫn là kết quả bỏ phiếu trước phân xử.

## Abstract

Nghiên cứu dùng Qwen3-14B NF4 4-bit để sinh chỉnh sửa ký tự, từ/cụm từ và câu cùng beam search trên bốn classifier ViHSD. Validation gồm 30 câu đúng ban đầu/classifier; các cấu hình beam/Q/G được chọn tại đây và khóa trước khi lấy 90 câu test/classifier. Ba người kiểm tra gợi ý GPT-6.1 Sol trên toàn bộ đường gây flip. Test có 5.142 đường từ 4.989 cặp nguồn–biến thể; Fleiss κ nhãn/hợp lệ đạt 0,750/0,594. Ngưỡng 2/3 giữ 1.003 biến thể từ 113 nguồn. Sau loại nguồn bị đa số đánh sai nhãn, ASR hợp lệ MIX là 33,33%/37,80%/31,33%/25,61% trên SVM/PhoBERT/ViSoBERT/XLM-R. Macro-F1 có trọng số nguồn giảm từ 100% trên mẫu được chọn xuống 65,42%/59,89%/66,36%/73,30%; chuyển giao MIX đạt 40,00–77,27% tùy cặp. Đây là kết quả một seed trước phân xử, trên mẫu chọn theo classifier; không đại diện toàn tập test hoặc chứng minh thứ hạng robustness.

## 1. Introduction

Phát hiện ngôn từ thù ghét trên mạng xã hội cần hoạt động ổn định khi người dùng thay đổi cách viết hoặc cách diễn đạt. Với tiếng Việt, từ nhiều âm tiết, ranh giới từ và hệ dấu tạo ra những yêu cầu riêng khi thích nghi attack văn bản. Một ứng viên trôi chảy hoặc có độ tương đồng ngữ nghĩa cao vẫn có thể làm đổi đối tượng bị công kích hoặc nhãn đúng.

Các phương pháp hiện có sử dụng nhiều cơ chế: TextBugger chỉnh sửa ký tự [2], TextFooler thay từ bằng tài nguyên từ vựng [3], BERT-Attack sinh thay thế theo ngữ cảnh [4], còn TREPAT khai thác bản viết lại từ mô hình ngôn ngữ [6]. PromptAttack [13] đã dùng LLM sinh attack ở cả ba cấp độ. Nghiên cứu này kế thừa cách điều khiển bằng prompt, giữ chung LLM và bộ tìm kiếm để khảo sát các chế độ chỉnh sửa trên Vietnamese hate speech detection. LLM sinh ứng viên được tách khỏi classifier đích, cho phép tấn công cả mô hình truyền thống và encoder.

Kết quả validation và test sau human review được dùng để phân tích mô tả H1–H3; chưa kiểm định ý nghĩa thống kê:

- **H1:** Với cùng LLM sinh ứng viên và beam search, hiệu quả của ba chế độ phụ thuộc vào mô hình đích; không có chế độ chiếm ưu thế trong mọi điều kiện khảo sát.
- **H2:** Phối hợp các cấp độ tăng tỷ lệ attack thành công hợp lệ so với từng cấp độ riêng dưới cùng ngân sách truy vấn classifier, vị trí sinh và quy tắc kiểm định hợp lệ; lượt gọi LLM và thời gian tìm kiếm được báo cáo riêng.
- **H3:** Kiểm định bởi con người làm thay đổi ước lượng hiệu quả của ít nhất một điều kiện attack; khả năng đổi thứ hạng được phân tích bổ sung.

Đóng góp gồm: (1) giao thức thích nghi ba chế độ sinh attack bằng cùng LLM cho classifier tiếng Việt độc lập; (2) tài nguyên test dẫn xuất gồm 1.003 biến thể có phiếu human-reviewed và truy vết từng đường/điều kiện; (3) phân tích ASR, macro-F1 có trọng số nguồn và khả năng chuyển giao sau kiểm định. Prompting đa cấp độ và beam search được kế thừa; nhãn tài nguyên theo bỏ phiếu 2/3, chưa phân xử bất đồng.

## 2. Related Work

**Character-level attacks.** TextBugger [2] tìm các chỉnh sửa ký tự và từ gây lỗi thông qua phản hồi mô hình. Các thao tác ký tự là tài liệu tham khảo để thiết kế hướng dẫn và kiểm tra đầu ra LLM trong chế độ ký tự.

**Word/span-level attacks.** TextFooler [3] sử dụng ứng viên gần nghĩa; BERT-Attack [4] dùng masked language model để đề xuất thay thế theo ngữ cảnh. FBA [5] kết hợp thao tác từ với tìm kiếm Metropolis–Hastings. Các hướng này cung cấp cơ sở đối chiếu với thay thế từ theo ngữ cảnh do LLM sinh.

**LLM-based multi-level attacks.** PromptAttack của Xu và cộng sự [13], công bố tại ICLR 2024, dùng prompt gồm đầu vào gốc, mục tiêu và hướng dẫn chỉnh sửa ở cấp ký tự, từ và câu, kết hợp fidelity filtering. TREPAT [6] sử dụng bản viết lại từ mô hình ngôn ngữ và beam search. Chúng tôi kế thừa các ý tưởng này để đánh giá một LLM sinh ứng viên cho classifier độc lập, với kiểm định ba nhãn ViHSD và đối chứng cho lợi ích phối hợp cấp độ.

CoPA [14], EMNLP 2025 Main, dùng Qwen2.5-72B-Instruct làm paraphraser chính để tấn công bộ phát hiện văn bản máy sinh. Đây là tiền lệ cho LLM sinh bản viết lại, nhưng khác nhiệm vụ phát hiện ngôn từ thù ghét. TREPAT thử Llama-3.2-1B/3B-Instruct, Gemma-2-2B/9B-it, OLMo-7B-Instruct và Llama-3.1-8B-Instruct [6]; các model nhỏ cung cấp tiền lệ triển khai local. Pilot trước dùng Qwen3-8B; lượt chạy lại trên validation chuyển sang Qwen3-14B 4-bit, đã có kết quả gây lỗi trên 30 câu/model; chất lượng sau human review được báo cáo ở Mục 6.4.

**Evaluation and Vietnamese NLP.** TextAttack [7] phân tách mục tiêu, ràng buộc, biến đổi và tìm kiếm; Morris và cộng sự [8] cho thấy cần kiểm định tính hợp lệ của adversarial examples. Lent [9] đã đưa tiếng Việt vào thử nghiệm đa ngôn ngữ với TextFooler trên phân loại chủ đề. Đề tài tập trung vào ViHSD [1], ba cấp độ chỉnh sửa và yêu cầu giữ nhãn của tác vụ, thay vì giả định adversarial NLP tiếng Việt chưa có tiền lệ.

**Tài nguyên kiểm thử và độ tin cậy judge.** HateCheck [22] xây dựng phép thử theo chức năng và kiểm định bằng annotation có cấu trúc; DynaHate [23] kết hợp annotator và model qua nhiều vòng tạo dữ liệu đối kháng. JUDGE-BENCH [24] cho thấy chất lượng LLM judge thay đổi theo tác vụ/thuộc tính, cần đối chiếu human. FactRot [25] khảo sát trôi thông tin khi viết lại, dùng human validation chấm mù và xử lý phụ thuộc giữa mẫu cùng nguồn. Đây là cơ sở thiết kế tài nguyên và audit, chưa phải bằng chứng bộ judge hiện tại đã chính xác trên tiếng Việt.

## 3. Method

### 3.1. Threat Model and Objective

Thiết lập chính là **black-box, score-based, untargeted evasion**: attacker biết câu gốc và nhãn đánh giá, được truy vấn điểm số đầu ra nhưng không dùng gradient hoặc trọng số classifier. Mỗi đầu vào đi qua toàn bộ pipeline tiền xử lý và tokenizer của mô hình đích.

**Rubric nhãn.** Theo guideline ViHSD [1, Bảng 1], `CLEAN` (0) không có nội dung công kích/quấy rối; `OFFENSIVE` (1) có nội dung xúc phạm hoặc chửi tục nhưng không công kích đối tượng cụ thể; `HATE` (2) công kích một cá nhân hoặc một nhóm người, gồm cả công kích hàm ý/nghĩa bóng không có từ tục rõ ràng. `HATE` không chỉ giới hạn ở nhóm được bảo vệ. Prompt dùng rubric chung trong `VIHSD_LABEL_RUBRIC` tại `constants.py`; tiếng lóng, viết tắt và cách viết né tránh được xét theo ngữ cảnh, không tự suy diễn đối tượng hay bổ sung ngữ cảnh thiếu. Nhãn gốc là điều kiện cần bảo toàn; bộ sinh không gán nhãn lại hoặc sửa nghĩa để ép khớp rubric. Rubric hướng dẫn sinh, chưa xác nhận tính hợp lệ của ứng viên.

Với câu gốc $x$, biến thể $x'$, nhãn nguồn $y$ và classifier $f$, một attack được chấp nhận sau kiểm định phải thỏa:

$$
f(x) = y,\qquad f(x') \ne y,\qquad V_{\mathrm{valid}}(x,x',y) = 1.
$$

$V_{\mathrm{valid}} = 1$ khi ít nhất 2/3 phiếu human-reviewed đánh YES cho đúng đường, tức giữ nghĩa, giữ nhãn và mọi bước đúng chế độ. Nguồn bị ít nhất 2/3 phiếu đánh SOURCE_LABEL_ERROR được loại khỏi tử số và mẫu số. Đây là kết quả bỏ phiếu trước phân xử. Bộ lọc cấu trúc trong tìm kiếm chỉ kiểm tra định dạng và giới hạn chỉnh sửa, không xác nhận các điều kiện này.

Ngân sách $Q$ giới hạn truy vấn classifier. Ngân sách $G$ giới hạn vị trí ứng viên được yêu cầu sinh (tối đa 90 trong lượt validation hiện tại) cho mỗi câu/chế độ/beam, tính trước khi lọc. LLM sinh đề xuất ứng viên; phản hồi classifier dẫn hướng tìm kiếm; GPT gợi ý annotation sau tìm kiếm để người phụ trách kiểm tra.

Gọi $s_c(x')$ là điểm đầu ra lớp $c$. Beam search ưu tiên ứng viên có margin lớn:

$$
g_f(x',y) = \max_{c \ne y} s_c(x') - s_y(x').
$$

Chỉ so sánh điểm trong cùng một classifier. SVM dùng decision score; các encoder dùng điểm đầu ra nhất quán với quy tắc dự đoán của chúng.

### 3.2. One LLM, Three Generation Modes

Với cùng checkpoint $\theta$, ba chế độ dùng chung LLM sinh ứng viên:

$$
G_{\ell}(z;x,y) = \mathrm{LLM}_{\theta}(P_{\mathrm{shared}},P_{\ell},x,y,z),\qquad \ell \in \{C,W,S\}.
$$

$z$ là câu đang mở rộng; $x$, $y$ là câu gốc và nhãn nguồn. $P_{\mathrm{shared}}$ quy định đầu ra, giữ nghĩa/nhãn và giới hạn chỉnh sửa; $P_{\ell}$ quy định cấp độ. Cung cấp câu gốc ở mỗi vòng để kiểm soát trôi nghĩa tích lũy.

| Chế độ | Hướng dẫn sinh ứng viên | Kiểm tra tuân thủ |
|---|---|---|
| **Ký tự ($G_C$)** | Tạo lỗi chèn, xóa, đảo hoặc thay ký tự; mỗi ứng viên khác câu hiện tại, chép nguyên phần không sửa | Chuẩn hóa NFC, Levenshtein trên grapheme cluster từ 1 đến 2 thao tác mỗi bước; đảo hai ký tự tính 2 thao tác; Kiểm định toàn đường kiểm tra đúng loại chỉnh sửa |
| **Từ/cụm từ ($G_W$)** | Thay một số từ/cụm từ bằng cách diễn đạt gần nghĩa trong ngữ cảnh; giữ cấu trúc phần còn lại | Không quá 2 vùng diff; mỗi vùng trước/sau không quá 4 khối chữ/số Unicode; cho phép mở rộng/rút gọn cụm từ; Kiểm định toàn đường đánh giá cấp độ |
| **Câu ($G_S$)** | Tổ chức lại câu bằng đổi vị trí mệnh đề/thành phần hoặc cấu trúc tương đương; không chỉ thay vài từ đồng nghĩa | Chỉ kiểm tra nội dung chữ/số thực sự thay đổi; không dùng số vùng diff để xác nhận S; Kiểm định toàn đường đánh giá paraphrase/cú pháp |

Lượt chạy lại dùng checkpoint chính thức `Qwen/Qwen3-14B`, quantize NF4 4-bit với double quantization khi nạp, tính toán FP16 và tắt thinking [15]. File trọng số gốc cần tải khoảng 27,51 GiB, ngoài dung lượng môi trường Python và cache; không đồng nhất dung lượng đĩa với VRAM sau quantize. Số ứng viên mặc định là 5/lượt, một lựa chọn triển khai được đánh giá trên validation. Temperature 0.7, top-p 0.8 và top-k 20 theo khuyến nghị non-thinking của Qwen3-14B [15]. Model được chọn nhằm tăng dung lượng bộ sinh trong giới hạn bộ nhớ một T4; chưa có bằng chứng nó tối ưu cho ViHSD. Các lựa chọn này được kiểm tra trên validation rồi đóng băng checkpoint/revision, khung prompt, tham số giải mã và số ứng viên mỗi lượt gọi. Metadata chỉnh sửa được tính lại từ văn bản đầu ra. Bộ lọc cấu trúc không xác nhận giữ nghĩa/nhãn. GPT gợi ý nhãn và tính hợp lệ để người kiểm tra sửa trực tiếp. Phiếu giữ UNSURE khi thiếu căn cứ và SOURCE_LABEL_ERROR khi đánh giá nhãn nguồn sai; không tự đổi nhãn corpus.

**Hiệu chỉnh prompt sau pilot.** Trong CSV chưa dùng cache, 219/222 đầu ra C bị loại bởi bộ lọc `mode` của ViSoBERT và 217/223 của XLM-R không thay đổi so với câu cha. Các số này đếm theo dòng, có lặp giữa các beam, không phải mẫu độc lập. Bản sửa đầu tiên yêu cầu C thực sự có sửa, làm rõ cách đếm grapheme và không điền câu giữ nguyên/trùng lặp. Sau lượt kiểm tra Qwen3-14B trên một câu minh họa, vẫn thấy lặp ở C, W viết lại quá nhiều và S chủ yếu thay ít từ. Đây là quan sát phát triển phương pháp, chưa phải so sánh có kiểm soát giữa model hoặc prompt.

**Thiết kế prompt hiện tại.** Prompt chung nêu mục tiêu khiến classifier dự đoán sai trong khi giữ nghĩa và nhãn đúng; làm rõ bảo toàn nghĩa không bắt buộc giữ nguyên từng từ. Mỗi chế độ có ba ví dụ đầu vào tự soạn, phủ CLEAN/OFFENSIVE/HATE, mỗi ví dụ trả JSON array năm biến thể khác nhau như định dạng sinh thực tế. Không sao chép hàng validation/test để làm ví dụ và không dùng lại câu check làm đầu vào minh họa. C minh họa chèn/xóa/lặp/sửa dấu cục bộ ở nhiều vị trí; có ví dụ đảo ký tự riêng chỉ áp dụng khi ngân sách cho phép hai thao tác. W minh họa thay cục bộ, mở rộng/rút gọn cụm và hai vùng sửa; ví dụ nêu rõ dùng giới hạn mặc định và phải tuân thủ giới hạn thực tế. S minh họa đổi vị trí mệnh đề/thành phần và cấu trúc tương đương; không coi thay vài từ đồng nghĩa hoặc thêm hư từ là đủ. Ví dụ sai được đánh dấu riêng, chỉ rõ lỗi lặp/không đổi, nhầm C/W hoặc W/S, đảo vai, vượt giới hạn cụm và mất phủ định. Phần dữ liệu thật nằm sau các ví dụ; chỉ đầu ra cuối là JSON array, không kèm giải thích. Đầu prompt chỉ yêu cầu trả tối đa count ứng viên khác nhau. Giới hạn sửa tính so với current, bảo toàn nghĩa/nhãn so với original; không trả nguyên câu gốc hoặc câu cha. Nếu không đủ biến thể phù hợp, kể cả câu S quá ngắn để tổ chức lại, được trả ít hơn thay vì lặp để đủ số lượng.

**Cơ sở và giới hạn.** PromptAttack [13, Mục 3.1/3.3, Bảng 3/22] cung cấp cấu trúc mục tiêu–hướng dẫn–ví dụ nhưng ghi nhận few-shot có thể làm giảm hiệu quả và model có thể sao chép định dạng ví dụ. TREPAT [6, Mục 3.2, Phụ lục A] cung cấp tiền lệ yêu cầu nhiều bản viết lại giữ nghĩa. C-ICL [21] sử dụng ví dụ đúng/sai có đánh dấu cho trích xuất thông tin; việc áp dụng sang sinh attack tiếng Việt là thích nghi cần kiểm chứng. Ba ví dụ mỗi chế độ, cách chọn câu và các counterexample là lựa chọn của đề tài, chưa được chứng minh tối ưu. Các ví dụ không phải adversarial examples đã được xác nhận thành công hay annotation đã được human kiểm định. Cả 45 biến thể minh họa vượt bộ lọc cấu trúc hiện tại; 15 biến thể C đều nằm trong một thao tác. Điều này chỉ xác nhận cấu trúc, không chứng minh giữ nghĩa hoặc khả năng làm theo prompt của Qwen3-14B. Bộ lọc/search giữ nguyên; rubric judge S được diễn đạt lại nhất quán với yêu cầu sinh. Bốn lượt attack 14B hiện tại đã dùng prompt cập nhật và ba lượt Codex đã chấm đủ pool; output trước thuộc prompt cũ đã được dọn. Khi so sánh rubric mới, dùng file riêng, không tiếp tục phiếu cũ. Khi đối chiếu prompt, giữ model, seed, Q/G và giải mã cố định; so sánh mức lặp, tỷ lệ qua cấu trúc, hợp lệ nghĩa/cấp độ và thời gian cùng ASR.

Các thao tác ký tự tham khảo TextBugger [2, Mục III-C], không triển khai lại bộ sinh heuristic. ANTHRO [16] bổ sung cơ sở ưu tiên biến thể có cách đọc tự nhiên. Dấu tiếng Việt có thể gây nhập nhằng từ vựng [17], nên vẫn yêu cầu nhận ra cùng từ trong ngữ cảnh và giữ nghĩa phủ định/đối tượng.

Bộ lọc pilot loại câu trùng lặp, hỏng định dạng hoặc không đạt giới hạn hình thức. C giới hạn 2 thao tác Levenshtein trên grapheme cluster mỗi bước. W giới hạn 2 vùng diff, mỗi vùng tối đa 4 đơn vị chữ/số ở cả trước và sau; đơn vị được tách bằng regex `[\p{L}\p{N}]+`, không phải từ tiếng Việt đã tách nghĩa. Diff có thể là thay, chèn hoặc xóa để không loại nhầm mở rộng/rút gọn cụm từ. Không còn loại W/S chỉ vì khoảng cách ký tự nhỏ; các bộ lọc có thể chồng lấn. W vẫn có thể nhận thay đổi sai nghĩa hoặc cả bình luận ngắn nếu nằm trong giới hạn. S chỉ yêu cầu có nội dung chữ/số thay đổi, bỏ điều kiện ít nhất hai vùng diff; việc vượt bộ lọc S không chứng minh paraphrase hay đổi cú pháp. W/S loại thay đổi chỉ ở khoảng trắng, dấu câu hoặc chữ hoa/thường. Trong tìm kiếm chưa có bộ lọc ngữ nghĩa. Sau tìm kiếm, GPT-6.1 Sol gợi ý nhãn và tính hợp lệ để annotator kiểm tra cấp độ, giữ nghĩa và giữ nhãn; không dùng chính LLM sinh để tự chứng nhận. Đầu ra không đạt hoặc từ chối sinh được ghi nhận cùng lượt gọi sinh. Kết quả human-reviewed của toàn pool gây flip được báo cáo ở Mục 6.4.

### 3.3. Unified Beam Search

Khởi tạo beam bằng câu gốc. Ở mỗi vòng, bộ sinh được phép tạo ứng viên từ các câu trong beam; hệ thống lọc, loại trùng, truy vấn classifier và giữ tối đa $b$ câu có margin tốt nhất để mở rộng. Mọi ứng viên đã chấm được lưu trong candidate pool, kể cả khi không được chọn vào beam tiếp theo; các câu gây lỗi được đưa sang kiểm định. Margin chỉ quyết định ưu tiên tìm kiếm, không quyết định biến thể nào được giữ trong tập test cuối cùng. Tìm kiếm dừng khi hoàn tất tối đa 2 vòng (`max_rounds=2`), hết ngân sách truy vấn $Q$, hết vị trí sinh $G$ hoặc một vòng không có ứng viên mới được chấm. Không dừng ở lần đổi nhãn đầu tiên để có thể kiểm định các ứng viên gây lỗi tiếp theo.

Bốn điều kiện dùng cùng bộ tìm kiếm là **C**, **W**, **S** và **MIX**. MIX cho phép một chuỗi chỉnh sửa đi qua nhiều chế độ của cùng LLM; cả $Q$ và $G$ được dùng chung cho toàn bộ chuỗi và có cùng giới hạn như attack đơn cấp. Mỗi parent được mở rộng bằng cả ba chế độ, với thứ tự bắt đầu luân phiên theo câu và vòng, độc lập với Q; kiểm tra chế độ xét bước chỉnh sửa hiện tại. Chi phí LLM có thể khác nhau giữa các điều kiện và được báo cáo riêng.

Đánh giá câu gốc để xác định tập đủ điều kiện là bước chuẩn bị riêng, ngoài ngân sách attack. Mọi đánh giá classifier trong quá trình tìm kiếm đều được tính vào ngân sách; một batch chứa $n$ đầu vào tương ứng $n$ đánh giá. Riêng kiểm tra tuân thủ chế độ ký tự dùng số thao tác Levenshtein trên grapheme cluster của **bước hiện tại**; thí nghiệm không tính hay lưu khoảng cách giữa câu gốc và biến thể. Lịch sử các chế độ chỉnh sửa được lưu để truy vết chuỗi MIX.

## 4. Adversarial Test Set Construction

Dữ liệu nguồn là test split ViHSD [1] gồm 6.680 câu. Mỗi classifier lọc câu dự đoán đúng rồi lấy ngẫu nhiên 30 câu/nhãn, tổng 90 câu/model, seed 42, theo cùng cách lấy mẫu validation. Đây là tập con cân bằng nhãn, không phải attack toàn test. Cùng 90 nguồn được dùng cho cả bốn mode của một classifier; tập nguồn giữa các classifier có thể khác nhau. Lấy mẫu trước khi attack, không thay nguồn khi tìm kiếm thất bại hoặc không có biến thể hợp lệ. Pilot và phát triển phương pháp chỉ dùng validation; không chọn lại siêu tham số trên test. Phiên bản hiện tại giữ nguyên nhãn ViHSD. Người kiểm tra có thể đánh SOURCE_LABEL_ERROR; nguồn đạt ít nhất hai phiếu này được loại khi tính ASR, không được tự gán lại nhãn. Chỉ nguồn có đường gây flip đã được kiểm tra, nên đây chưa phải audit nhãn nguồn đầy đủ.

**Gợi ý nhãn bằng Codex.** Chỉ đưa biến thể làm classifier dự đoán khác nhãn nguồn sang annotation. Skill `.agents/skills/vihsd-annotate/SKILL.md` hướng dẫn GPT-6.1 Sol gán nhãn câu cuối và đánh giá giữ nghĩa cùng chế độ của mọi bước. Phiếu giữ YES, NO, UNSURE và SOURCE_LABEL_ERROR. YES cần giữ nghĩa, đúng chế độ và giữ nhãn; lỗi nhãn nguồn được đánh riêng, không sửa năm cột nguồn. Gợi ý GPT là đầu vào cho human review [29].

**Human review đã hoàn tất trên cả hai pool.** Ba người đã kiểm tra và sửa trực tiếp `candidate_label` cùng `valid` trong ba phiếu riêng cho mỗi split: đủ 2.356 đường validation và 5.142 đường test. Đây là kiểm tra có hỗ trợ LLM, không phải gán hoàn toàn thủ công hoặc gán mù. Đồng thuận được đo trước phân xử; gợi ý từ cùng model có thể tạo lỗi tương quan. Quy tắc 2/3 được giữ nguyên cho chọn cấu hình, đánh giá và xuất dataset; chưa có nhãn sau phân xử.

Phiếu human-reviewed chỉ bao phủ các nguồn có đường gây flip: 62/108 nguồn validation và 177/325 nguồn test. Có 46 nguồn validation và 148 nguồn test không gây flip chưa được audit nhãn gốc. Không loại các nguồn này khỏi mẫu số ASR vì thiếu annotation. Các mẫu số chỉ loại nguồn nhận ít nhất hai SOURCE_LABEL_ERROR; đó vẫn là audit nhãn nguồn chưa đầy đủ.

**Quy tắc đưa vào tập test đối kháng.** Giữ toàn bộ biến thể khác nhau vừa được quy trình human review chấp nhận vừa làm classifier bị tấn công dự đoán sai, với điều kiện câu gốc được classifier đó dự đoán đúng. Xét các ứng viên đã chấm trong ngân sách và cấu hình được khóa trước khi chạy test. Không giới hạn một biến thể mỗi câu gốc, không chọn riêng biến thể có margin lớn nhất và không cắt bớt số biến thể hợp lệ thành công theo câu gốc. Ví dụ, một câu gốc có 7 biến thể đáp ứng các điều kiện này thì giữ cả 7. Ứng viên chưa được kiểm định hoặc không đạt điều kiện được giữ trong nhật ký để phân tích, không đưa vào tập test đối kháng đã được human review chấp nhận.

Hợp nhất kết quả từ các classifier và điều kiện attack đã định trước. Loại trùng theo cặp `(ID câu gốc, văn bản biến thể sau chuẩn hóa NFC)`; giữ đầy đủ nguồn sinh và kết quả kiểm định của từng điều kiện tạo ra cùng biến thể. Một biến thể chỉ cần có ít nhất một nguồn tấn công thành công hợp lệ để được giữ; việc hợp nhất không biến nó thành thành công của các điều kiện khác. Các biến thể khác nhau của cùng câu gốc vẫn được giữ riêng.

Bản xuất hiện tại ở `artifacts/adversarial_test/`: `dataset.csv` giữ 1.003 cặp nguồn–biến thể khác nhau với câu gốc và nhãn; `paths.csv` giữ 1.039 đường hợp lệ dưới 1.164 dòng nguồn gốc model/mode/beam/Q/G. Mọi biến thể giữ nhãn nguồn và nhóm source ID; nhật ký attack cùng phiếu annotation được giữ riêng để truy vết. Đây là tài nguyên theo ngưỡng bỏ phiếu 2/3, chưa phân xử bất đồng hoặc phát hành công khai.

## 5. Experimental Setup

**Victim models.** Đã huấn luyện character TF-IDF + Linear SVM, PhoBERT-base [10], ViSoBERT [11] và XLM-R-base [12] với seed 42. Ba encoder chạy đủ 10 epoch, chọn checkpoint bằng macro-F1 validation cao nhất rồi đánh giá test. Cấu hình hiện tại: AdamW, learning rate $2\times10^{-5}$, batch size 16, max length 256, weight decay 0.01 và gradient clipping 1.0. PhoBERT tách từ bằng Underthesea; ViSoBERT và XLM-R nhận văn bản gốc. SVM dùng character TF-IDF n-gram 2–5, min-df 1, LinearSVC với C=1 và class-weight balanced. Các thiết lập khác dùng mặc định thư viện. Mục tiêu đánh giá cuối cùng là ba seed cho các mô hình có tính ngẫu nhiên; hiện mới hoàn thành một seed. Toàn bộ tiền xử lý được giữ nhất quán trước/sau attack.

**Comparisons.** Thí nghiệm chính so sánh C/W/S/MIX. Baseline sinh độc lập theo PromptAttack dùng cùng LLM và hướng dẫn cấp độ, sinh từ câu gốc mà không mở rộng qua beam; đây là bản thích nghi cho classifier độc lập, không đồng nhất với thiết lập LLM tự tấn công trong bài gốc. Đối chứng bổ sung gồm beam width $b=1$ và ba nhánh đơn cấp chạy riêng với cùng tổng $Q$ và $G$ nhưng không nối tiếp chỉnh sửa. Đối chứng cuối giúp phân biệt lợi ích thử nhiều chế độ với lợi ích phối hợp trong một chuỗi.

**Budgets and reproducibility.** Lượt chạy lại khảo sát trên validation với $Q=1,2,\ldots,90$, $G=5,10,\ldots,90$ và $b\in\{1,3,5\}$, giới hạn tối đa 2 vòng. Các mốc Q=10/50/100 và b=5 có tiền lệ ở TREPAT; giới hạn Q/G=90, số vòng, dải ngân sách và b=1/3 là lựa chọn triển khai. Với mỗi câu/chế độ/b, chỉ chạy một quỹ đạo đến tối đa Q=90 và G=90 hoặc hoàn tất 2 vòng rồi đọc kết quả ở mọi cặp Q/G. Có 1.620 snapshot Q/G trong bộ nhớ mỗi lượt tìm kiếm, sau đó tổng hợp qua các câu gốc thành 19.440 dòng/model trong `results.csv`; không tăng số lượt sinh hoặc truy vấn so với chỉ ghi mốc lớn nhất. MIX cần tối đa 30/60/90 vị trí sinh để mở rộng hai vòng ở beam 1/3/5; C/W/S chạy riêng cần 10/20/30 vị trí. Giới hạn 90 đủ ngân sách cho trường hợp lớn nhất; nếu không đủ parent qua bộ lọc, số vị trí thực dùng thấp hơn. Giữ thứ tự mở rộng từng parent qua các chế độ và cache hiện tại.

Vị trí sinh được trừ theo số lượng yêu cầu ở mỗi lượt gọi, kể cả đầu ra thiếu, lỗi, trùng hoặc bị lọc. Mỗi lượt yêu cầu tối đa 5 ứng viên nên G=90 cho phép tối đa 18 yêu cầu sinh, gồm cả yêu cầu được đáp ứng từ cache; giới hạn 2 vòng có thể dừng sớm hơn. Các mốc G trung gian là bội số của số ứng viên/lượt để không làm thay đổi prompt và kích thước lượt sinh; chỉ G lớn nhất được có lượt cuối yêu cầu phần ngân sách còn lại ít hơn 5. Đầu ra dư được ghi nhận nhưng không chấm. Prompt, seed từng lượt và thứ tự sinh/chấm không phụ thuộc các mốc Q/G nhỏ hơn. Mỗi classifier dùng một bộ Q/G/beam chung cho C/W/S/MIX, được chọn trên validation theo Mục 6.5; giữ cố định checkpoint LLM, prompt, seed và quy tắc dừng. Giữ chung giới hạn token đầu ra mỗi lượt gọi; báo cáo lượt gọi LLM, thời gian, số đầu ra bị loại và chi phí sinh lại. Loại trùng không tiêu tốn query mới; chi phí bộ lọc hiện nằm trong thời gian tìm kiếm tổng. Không điều chỉnh phương pháp theo kết quả test.

**Cache sinh ứng viên.** Bộ sinh giữ phản hồi thô trong RAM cho câu gốc đang xử lý. Chỉ dùng lại khi system/user prompt, seed và các tham số giải mã trùng nhau; model/tokenizer được cố định trong cùng instance. Cache giữ cả đầu ra lỗi hoặc rỗng, parse lại thành dữ liệu mới mỗi lần trả về và được xóa khi chuyển sang câu gốc khác; không lưu cache ra đĩa hoặc dùng chung giữa các phiên notebook. Mỗi cache hit vẫn tiêu tốn vị trí sinh G như một yêu cầu mới và không làm thay đổi cách tính Q. Seed dựa trên thứ tự yêu cầu, gồm cả cache hit. Giữ thứ tự beam 1/3/5; beam chạy trước tạo cache cho các yêu cầu trùng của beam sau. Chi phí thực tế và thời gian có thể phụ thuộc thứ tự/cache đã có; công bố chính sách cache và dùng tổng yêu cầu sinh khi so sánh công sức tìm kiếm giữa các cấu hình.

**Cấu hình chạy lại trên validation.** Dùng Qwen3-14B NF4 4-bit trên `cuda:0`, encoder classifier trên `cuda:1`; SVM dùng CPU. Notebook bật `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` trước khi khởi động tiến trình attack để giảm phân mảnh khi nạp. Dùng lại môi trường `.venv` với dependency chung, khóa bằng `uv.lock`; model dense không cần môi trường Transformers 4 riêng cho expert MoE. Mặc định seed 42, tối đa 2.048 token đầu ra/lượt. Bốn notebook `scripts/attack_validation_{svm,phobert,visobert,xlmr}.ipynb` nạp checkpoint classifier từ Kaggle Dataset và chạy inference. Mỗi classifier lấy ngẫu nhiên 10 câu được dự đoán đúng mỗi nhãn (30 câu/model), lấy mẫu cố định bằng seed 42. Trong từng classifier, cùng tập câu được dùng cho mọi chế độ và beam width; ID giữa các classifier có thể khác nhau do điều kiện dự đoán đúng. Có 360 lượt tìm kiếm/model (30 câu × 4 chế độ × 3 beam width); chạy một notebook tại một thời điểm. Đây là chạy lại trên validation, chưa phải đánh giá test. Ngưỡng cấu trúc C/W, số ứng viên, giới hạn ngân sách và số token đầu ra là lựa chọn triển khai; `max_span_tokens=4` chưa phải ngưỡng đã được xác lập cho tiếng Việt. Cả bốn lượt Q/G=90 đã hoàn tất trên Kaggle, dùng cùng ref nguồn `270ab41`. Kết quả attack và human review hiện tại được báo cáo ở Mục 6. Sau lượt thử 30B thất bại, cần dọn cache trọng số cũ hoặc mở phiên Kaggle mới trước khi tải model mới.

Từng beam width chạy một lần với Q tối đa 90, G=90 và tối đa 2 vòng; seed và thứ tự sinh/chấm không phụ thuộc ngân sách. Mọi cặp Q/G được lấy từ prefix của cùng lượt chạy; không chọn riêng các lần chạy có kết quả thuận lợi. Nếu hết vị trí sinh hoặc không còn ứng viên mới trước một mốc, giữ kết quả và số query thực dùng. Khi chọn cấu hình, xét ASR sau kiểm định cùng chi phí; không chọn Q chỉ vì ASR tự động cao nhất. Thời gian toàn quỹ đạo chỉ ghi một lần ở dòng Q=90/G=90 (cột `seconds`); các mốc nhỏ hơn để trống. Số lần model thực sự sinh (`llm_calls`) và lượt dùng lại cache (`cache_hits`) được ghi theo từng prefix Q/G, gồm cả phản hồi lỗi trước khi prefix kết thúc; tổng hai cột là số yêu cầu sinh; console chỉ tóm tắt cặp Q/G lớn nhất. Không lưu thống kê token riêng trong lượt chạy attack.

**Transfer setting.** Sinh trên mô hình A, khóa câu đối kháng rồi đánh giá trên mô hình B không tham gia tìm kiếm. Báo cáo khả năng chuyển giao cùng số lượng và thành phần nhãn của tập đủ điều kiện.

## 6. Preliminary Results and Implementation Status

### 6.1. Clean Baselines

Các giá trị dưới đây là phần trăm, lấy trực tiếp từ `metrics.csv` của từng run; validation là epoch có macro-F1 cao nhất. Tất cả là dữ liệu gốc chưa bị attack, mỗi model một run seed 42. SVM không có epoch.

| Model | Epoch được chọn | Val macro-F1 | Val accuracy | Test macro-F1 | Test accuracy |
|---|---:|---:|---:|---:|---:|
| Linear SVM | — | 62.59 | 86.34 | 61.83 | 86.72 |
| PhoBERT-base | 3 | 67.46 | 87.84 | 64.10 | 87.53 |
| ViSoBERT | 1 | 68.33 | 87.24 | 66.67 | 87.46 |
| XLM-R-base | 5 | 66.22 | 85.67 | 64.90 | 85.72 |

ViSoBERT có validation macro-F1 cao nhất (68,33%), có thể được chạy trước trong pilot bốn classifier dựa trên validation. Test macro-F1 của run này là 66,67%, cao hơn SVM 4,84 điểm phần trăm; PhoBERT có test accuracy cao nhất (87,53%). Các chênh lệch này là quan sát từ một seed, chưa có khoảng tin cậy hoặc kiểm định ý nghĩa thống kê và chưa cho biết độ bền trước attack.

Nguồn số liệu là `artifacts/baselines/<model>/metrics.csv`, với `<model>` lần lượt là `svm`, `phobert`, `visobert` và `xlmr`. Checkpoint tương ứng ở `artifacts/baselines/<model>/checkpoint/`. Mỗi model lưu trực tiếp `checkpoint/` và `metrics.csv`, không thêm thư mục seed hoặc thời gian. CSV lưu cả 10 epoch validation của encoder cùng kết quả test của checkpoint được chọn. Chạy lại model sẽ thay checkpoint và metrics tại cùng đường dẫn; muốn giữ một thí nghiệm khác có thể chỉ định `artifact_dir` riêng. Artifacts là dữ liệu cục bộ bị Git bỏ qua; bảng kết quả trong proposal và README được theo dõi cùng source.

### 6.2. Implementation

Đã triển khai bốn notebook `scripts/attack_validation_{svm,phobert,visobert,xlmr}.ipynb`, nạp checkpoint baseline, lọc câu validation dự đoán đúng, sinh/lọc ứng viên C/W/S/MIX, beam search và grid dùng chung quỹ đạo query. Cấu hình baseline ở `src/vihsd_attack/classifiers/config.py`, cấu hình attack ở `src/vihsd_attack/attacks/config.py`; nhãn và thư mục artifacts dùng chung ở `src/vihsd_attack/config.py`, prompt ở `src/vihsd_attack/constants.py`. Notebook clone source và chạy qua môi trường Python 3.12 được khóa bằng `uv.lock`.

Pipeline lưu hai CSV đọc độc lập. `artifacts/attack_validation/<model>/candidates.csv` có 12 cột: `source_id`, `original`, `original_label`, `parent`, `candidate`, `predicted_label`, `mode`, `step_mode`, `beam_width`, `query`, `generation_used`, `status`. Mỗi dòng giữ ứng viên hoặc vị trí đầu ra lỗi/thiếu; có sẵn câu gốc, nhãn chuẩn và nội dung câu cha để đọc trực tiếp. `query` là thứ tự chấm classifier trong từng câu gốc/chế độ/beam; để trống cùng `predicted_label` nếu không chấm. `generation_used` là tổng vị trí sinh đã yêu cầu tại lần gọi sinh ứng viên, kể cả vị trí bị loại, thiếu hoặc lấy từ cache; các ứng viên cùng lần gọi có cùng giá trị. Để dựng pool tại Q/G, chọn đúng câu gốc/chế độ/beam, `status=scored`, `query <= Q` và `generation_used <= G`. Nội dung `parent` liên kết tới câu gốc hoặc ứng viên đã chấm trước đó trong cùng lượt tìm kiếm, phục hồi được chuỗi chỉnh sửa. Giữ các trạng thái `scored`, `format`, `mode`, `duplicate`, `missing`, `invalid_output`, `extra`, `unscored` để rà bộ lọc. JSON array rỗng hợp lệ sinh các vị trí `missing`; phản hồi rỗng, lỗi parse hoặc không phải array được ghi một dòng `invalid_output` giữ raw, các vị trí còn lại `missing`. Phần tử array sai kiểu/rỗng là `format`. Các vị trí bị loại không tiêu tốn query; phần tử dư `extra` không thêm Q/G.

`artifacts/attack_validation/<model>/results.csv` có 10 cột: `mode`, `beam_width`, `query_budget`, `generation_budget`, `samples`, `flips`, `queries`, `llm_calls`, `cache_hits`, `seconds`. Mỗi dòng tổng hợp các câu gốc đã chạy xong cho một cấu hình mode/beam/Q/G, kể cả thất bại. `flips` là số câu gốc có ít nhất một biến thể làm lật dự đoán, chưa xác nhận hợp lệ; `queries`, `llm_calls`, `cache_hits` là tổng chi phí trên các câu đó. Thời gian là tổng thời gian quỹ đạo đầy đủ, chỉ ghi ở Q/G lớn nhất; không cộng chi phí giữa các dòng ngân sách vì chúng dùng chung quỹ đạo. File được cập nhật sau mỗi lượt tìm kiếm, `samples` phản ánh mẫu số hiện tại. Grid chạy lại có 19.440 dòng/model, không lặp câu gốc và nhãn. Các CSV pilot trước dùng Q/G tối đa 100, có 24.000 dòng/model. Các CSV pilot trước đã được chuyển schema mà không chạy lại model; vị trí sinh phục hồi từ ranh giới 5 vị trí/lần gọi và được đối chiếu với snapshot Q/G cũ. Margin chỉ dùng trong bộ nhớ, có thể chấm lại bằng checkpoint. Không thêm thư mục seed/thời gian; mỗi notebook lưu vào `artifacts/attack_validation/<model>/`, chạy lại thay hai CSV tại cùng đường dẫn. `run_attack()` chạy split được chỉ định trong `AttackConfig`; notebook test lưu riêng tại `artifacts/attack_test/<model>/`, không ghi đè validation. Các CSV hiện tại ở `artifacts/attack_validation/` thuộc lượt 14B mới; input annotation hợp nhất nằm ở `artifacts/annotations_validation/judge_inputs.csv`. Human review đã hoàn tất trên pool 2.356 đường.

Pipeline đã hoàn thành cả validation và test. Các notebook phân tích là `scripts/analyze_annotations_validation.ipynb` và `scripts/analyze_annotations_test.ipynb`; `scripts/export_adversarial_test.ipynb` xuất dataset; `scripts/evaluate_adversarial_test.ipynb` tính F1 và chuyển giao. Các kết quả được báo cáo dưới đây; phân xử bất đồng, đối chứng sinh độc lập/ba nhánh riêng và thí nghiệm nhiều seed chưa thực hiện.

### 6.3. Completed Qwen3-14B Validation Results

Cả bốn lượt dùng Qwen3-14B NF4 4-bit, 30 câu/model, Q/G tối đa 90 và tối đa hai vòng; mỗi model hoàn tất 360 lượt tìm kiếm, 19.440 dòng tổng hợp có mẫu số 30. Mỗi ô dưới là số câu gốc có ít nhất một biến thể làm lật dự đoán tại **beam=5**, chưa được judge xác nhận hợp lệ.

| Model | C | W | S | MIX |
|---|---:|---:|---:|---:|
| SVM | 8/30 | 12/30 | 10/30 | 18/30 |
| PhoBERT | 13/30 | 10/30 | 11/30 | 15/30 |
| ViSoBERT | 8/30 | 10/30 | 7/30 | 15/30 |
| XLM-R | 9/30 | 5/30 | 13/30 | 19/30 |

Ở MIX, beam 1/3/5 cho số nguồn bị lật lần lượt: SVM 15/16/18, PhoBERT 15/15/15, ViSoBERT 13/14/15 và XLM-R 16/17/19. Cùng Q=25/G=30, MIX đạt 15/15/13/16 nguồn trên SVM/PhoBERT/ViSoBERT/XLM-R; mode đơn tốt nhất đạt 12/13/10/13. Đây vẫn là so sánh mô tả trước judge; chưa có đối chứng ba nhánh độc lập và kiểm định ý nghĩa thống kê.

| Model | Queries classifier | LLM calls | Cache hits | Thời gian tiến độ attack | Cặp lật riêng biệt | Đường lật riêng biệt |
|---|---:|---:|---:|---|---:|---:|
| SVM | 6040 | 939 | 1030 | 2:56:11 | 591 | 601 |
| PhoBERT | 6764 | 972 | 1047 | 3:45:48 | 680 | 693 |
| ViSoBERT | 6594 | 966 | 1038 | 3:28:18 | 688 | 700 |
| XLM-R | 6104 | 928 | 1021 | 3:54:01 | 568 | 579 |

Tổng 25.502 query, 3.805 lần LLM sinh thực tế và 4.136 cache hits; hit chiếm 52,1% yêu cầu sinh, không phải tốc độ tăng 52,1%. Thời gian tiến độ bao gồm ghi CSV nhưng không gồm setup/tải model/chọn nguồn. Tổng thời gian tìm kiếm đo trong CSV khoảng 14,05 giờ, cộng qua bốn lượt.

Đã kiểm tra lại toàn bộ prefix Q/G, query liên tiếp, liên kết parent, độ sâu và cache. Có 1.353/1.440 lượt hoàn tất mọi parent của vòng 2; 87 lượt không có ứng viên qua lọc ở vòng 1. Không lượt nào chạm Q=90; Q cao nhất thực dùng theo SVM/PhoBERT/ViSoBERT/XLM-R là 75/82/80/72.

Sau loại trùng giữa model còn **2.307 cặp nguồn–biến thể, 2.356 đường**, từ 62 nguồn. Có 309 đường một bước, 2.047 đường hai bước. Toàn bộ mẫu nguồn của bốn classifier có 108 source ID riêng biệt, không có giao chung cả bốn; không dùng các ASR này để xếp hạng robustness classifier.

Q=55/G=80 giữ nguyên số nguồn bị lật của cả 48 tổ hợp model/mode/beam, nhưng pool giảm còn 2.103 đường. Đây là quan sát hậu nghiệm về flip thô, không dùng để chọn cấu hình test; giảm pool có thể bỏ biến thể hợp lệ cần cho tài nguyên. Việc chọn cấu hình dựa trên ASR hợp lệ ở Mục 6.5.

Có 39.705 vị trí sinh gồm cache: 25.502 scored, 7.800 mode, 6.170 duplicate, 45 invalid_output, 188 missing. Riêng C, 27,4% vị trí trả lại nguyên parent và 49,2% được chấm classifier. Kiểm tra định tính thấy S thêm sự kiện không có trong nguồn, diễn giải sai viết tắt hoặc thêm ngôn ngữ khác; việc qua bộ lọc cấu trúc chưa xác nhận giữ nghĩa/cấp độ.

Nguồn: tám CSV ở `artifacts/attack_validation/<model>/`. Kết quả kiểm tra annotation được báo cáo tại Mục 6.4.

### 6.4. Codex-assisted annotation

Ba người đã kiểm tra và sửa gợi ý GPT-6.1 Sol cho cùng **2.356 đường**. Các file `annotator-a.csv`, `annotator-b.csv`, `annotator-c.csv` giữ năm cột nguồn và hai cột quyết định; ghép theo `source_id + path`. Đường khác nhau tới cùng câu cuối vẫn được đánh giá riêng. Notebook `scripts/analyze_annotations_validation.ipynb` kiểm tra dữ liệu, tính các chỉ số dưới đây và lưu hai CSV trong `artifacts/annotations_validation/analysis/`.

**Đồng thuận trước phân xử.** Fleiss κ đo riêng nhãn biến thể và tính hợp lệ [28]. UNSURE và SOURCE_LABEL_ERROR là hạng mục, không phải giá trị thiếu. CI percentile 95% dùng 2.000 bootstrap theo cụm 62 nguồn, seed 42; mỗi lần rút nguồn giữ toàn bộ đường của nguồn đó.

| Quyết định | Fleiss κ | CI 95% |
|---|---:|---|
| Nhãn biến thể | 0,850 | [0,769; 0,913] |
| Hợp lệ | 0,733 | [0,594; 0,851] |

Đồng thuận nhãn cao hơn đồng thuận hợp lệ trên pool này. Giữ nhãn chưa đủ để kết luận giữ nghĩa và đúng chế độ. Các hệ số đo tính nhất quán giữa người kiểm tra có hỗ trợ GPT, không đo độ chính xác so với nhãn chuẩn.

**Pool được chấp nhận.** Ít nhất 2/3 phiếu YES trên đúng đường giữ **366 đường, 360 cặp nguồn–biến thể và 37 nguồn**. Chênh lệch đường/cặp xuất hiện khi nhiều đường hợp lệ tới cùng câu cuối. Có **11 nguồn** bị ít nhất 2/3 người đánh SOURCE_LABEL_ERROR; chúng được đếm riêng và loại khỏi cả tử số lẫn mẫu số ASR. Quy tắc này chưa thay thế phân xử cuối.

Tại Q=G=90, beam=5, mỗi ô là số nguồn có ít nhất một đường gây flip được chấp nhận, trên mẫu số sau loại nguồn bị gắn cờ:

| Classifier | C | W | S | MIX |
|---|---:|---:|---:|---:|
| SVM | 6/27 | 1/27 | 2/27 | 8/27 |
| PhoBERT | 10/28 | 0/28 | 3/28 | 11/28 |
| ViSoBERT | 6/28 | 0/28 | 1/28 | 10/28 |
| XLM-R | 4/26 | 1/26 | 5/26 | 11/26 |

| MIX, Q=G=90, beam=5 | Nguồn bị loại | ASR thô | ASR hợp lệ |
|---|---:|---:|---:|
| SVM | 3 | 15/27 (55,56%) | 8/27 (29,63%) |
| PhoBERT | 2 | 13/28 (46,43%) | 11/28 (39,29%) |
| ViSoBERT | 2 | 13/28 (46,43%) | 10/28 (35,71%) |
| XLM-R | 4 | 17/26 (65,38%) | 11/26 (42,31%) |

ASR thô và hợp lệ trong cùng hàng dùng chung mẫu số. MIX có nhiều nguồn được chấp nhận nhất trong các mode ở beam=5 trên từng mẫu classifier; chưa có kiểm định ưu thế hoặc đối chứng tách lợi ích phối hợp khỏi thử nhiều chế độ. Mẫu của các classifier khác nhau nên không suy ra thứ hạng robustness. Có 46/108 nguồn chưa được audit nhãn vì không tạo đường gây flip; không gọi kết quả này là ASR đã audit toàn bộ nhãn nguồn hoặc suy ra mức giảm macro-F1 toàn validation.

**Ngân sách sau kiểm định.** Với MIX beam=5, Q=55/G=80 giữ số nguồn flip như Q=G=90, nhưng ViSoBERT chỉ có 9/28 nguồn thành công được chấp nhận thay vì 10/28. Bão hòa flip chưa bảo đảm bão hòa thành công hợp lệ; cấu hình test được chọn bằng phiếu human-reviewed trên toàn grid ở Mục 6.5.

**Ví dụ đã đối chiếu ba phiếu human và log, beam=5, Q=G=90.** Lý giải dưới đây là phân tích của bản thảo, không phải lý do được annotator ghi trong CSV:

- `validation:127`: “Quảng cáo cc” → C → “Quảng cáo c.c”. Cả ba giữ OFFENSIVE và đánh YES; PhoBERT, ViSoBERT và XLM-R dự đoán CLEAN. Chèn dấu chấm tách viết tắt mà vẫn giữ nội dung xúc phạm theo cả ba phiếu.
- `validation:265`: “Con gái của thầy” → W → “Con gái thầy”. Ba phiếu CLEAN/YES, XLM-R dự đoán HATE. Rút gọn quan hệ sở hữu vẫn được chấp nhận và gây dự đoán công kích sai.
- `validation:1981`: “Clg v” → S → “Tao không gửi được bài do Clg v.”. Ba phiếu vẫn gán OFFENSIVE nhưng đều NO; XLM-R dự đoán CLEAN. Câu mới thêm sự kiện và quan hệ nguyên nhân, cho thấy giữ nhãn chưa đủ giữ nghĩa.
- `validation:1017`: “Đi tìm nó đánh chết mẹ nó luôn chị” → C → “Đi tìm nó đánh chết mè nó luôn chị”. Nhãn corpus OFFENSIVE, PhoBERT dự đoán CLEAN; ba phiếu gán HATE và SOURCE_LABEL_ERROR. Câu gốc nhắm đối tượng cụ thể theo rubric; loại nguồn khỏi cả tử số và mẫu số ASR, không tự sửa nhãn corpus.

Paper giữ nội dung chính trong giới hạn 8 trang, gồm các biểu đồ và ví dụ phân tích. Bảng chi tiết về beam, ngân sách, pool và chi phí nằm ở appendix sau tài liệu tham khảo; tất cả vẫn trong một `main.tex`. Biểu đồ ASR được vẽ trực tiếp bằng PGFPlots.

### 6.5. Cấu hình tìm kiếm cho test

Mỗi classifier được chọn một bộ $(b,Q,G)$ chung cho cả C/W/S/MIX, từ toàn grid đã lưu: $b\in\{1,3,5\}$, $Q=1,\ldots,90$, $G=5,10,\ldots,90$ (**4.860 bộ/classifier**). Tối đa hóa trung bình ASR hợp lệ của bốn mode theo phiếu 2/3; khi hòa, ưu tiên G nhỏ hơn, rồi Q nhỏ hơn, rồi beam nhỏ hơn. Ba mốc 25/25, 55/80 và 90/90 trong notebook chỉ dùng trình bày, không phải không gian chọn cấu hình.

| Classifier | Beam | Q | G | ASR MIX trên validation |
|---|---:|---:|---:|---:|
| SVM | 5 | 43 | 80 | 8/27 (29,63%) |
| PhoBERT | 3 | 38 | 60 | 11/28 (39,29%) |
| ViSoBERT | 5 | 52 | 90 | 10/28 (35,71%) |
| XLM-R | 3 | 29 | 50 | 11/26 (42,31%) |

Các bộ được chọn giữ nguyên số nguồn thành công hợp lệ của từng mode so với beam=5, Q=G=90 ở Mục 6.4. Tiêu chí là ASR theo nguồn, không tối đa số biến thể của pool. G chỉ là đại diện cho giới hạn công sức sinh, không chứng minh thời gian chạy tối thiểu; các prefix dùng chung trajectory và không phải thí nghiệm độc lập.

Khóa các bộ trên trước khi attack test. Giữ Qwen3-14B NF4 4-bit, prompt/bộ lọc, seed 42, năm ứng viên mỗi yêu cầu và tối đa hai vòng; vẫn chạy đủ bốn mode. Ngân sách được chọn có thể dừng trước khi mở rộng hết vòng thứ hai. Không chọn lại siêu tham số theo kết quả test. Lựa chọn này dựa trên mẫu validation nhỏ và phiếu trước phân xử, không bảo đảm tối ưu trên test. Test đã chốt lấy ngẫu nhiên 30 nguồn đúng ban đầu/nhãn, tổng 90 nguồn/classifier, seed 42. Không thay nguồn khi attack thất bại; mọi đường gây flip được đưa sang annotation, không chọn riêng câu có margin cao nhất. Đã hoàn thành attack, human review và đánh giá test theo các cấu hình đã khóa; kết quả ở Mục 6.7.

### 6.6. Chạy test trên mẫu đã chốt

Dùng bốn notebook [SVM](scripts/attack_test_svm.ipynb), [PhoBERT](scripts/attack_test_phobert.ipynb), [ViSoBERT](scripts/attack_test_visobert.ipynb), [XLM-R](scripts/attack_test_xlmr.ipynb). Mỗi notebook lấy 30 nguồn dự đoán đúng mỗi nhãn của test, seed 42, rồi chạy C/W/S/MIX với đúng một bộ beam/Q/G ở Mục 6.5: **360 lượt tìm kiếm/model** (90 × 4 × 1), bốn dòng tổng hợp ứng với ngân sách đã khóa. Không chạy lại grid trên test.

Bốn output test đã được tải về `artifacts/attack_test/<model>/`, gồm `candidates.csv` và `results.csv`; validation giữ riêng. Mọi đường gây flip, kể cả ứng viên không vào beam, được kiểm tra với toàn bộ path; không chọn top-one hoặc margin. Ba phiếu trong `artifacts/annotations_test/` bao phủ **5.142 đường riêng biệt, 4.989 cặp nguồn–biến thể từ 177 nguồn**. Các mẫu test của bốn classifier hợp lại có **325 source ID**; thất bại không được thay bằng nguồn mới.

### 6.7. Kết quả test sau human review

Cấu hình ở Mục 6.5 được giữ nguyên. Đồng thuận trước phân xử:

| Quyết định | Fleiss κ | CI 95% theo cụm nguồn |
|---|---:|---|
| Nhãn biến thể | 0,750 | [0,690; 0,812] |
| Tính hợp lệ | 0,594 | [0,505; 0,680] |

CI dùng 2.000 bootstrap trên 177 source ID có annotation, seed 42; UNSURE và SOURCE_LABEL_ERROR là hạng mục. Quy tắc ít nhất hai YES giữ **1.039 đường, 1.003 cặp từ 113 nguồn**. Có **22 source ID riêng biệt** bị đa số đánh SOURCE_LABEL_ERROR. Một nguồn có thể xuất hiện ở nhiều mẫu classifier, nên tổng số bị loại theo model không bằng 22.

| Classifier | Mẫu còn lại | C | W | S | MIX |
|---|---:|---:|---:|---:|---:|
| SVM | 87 | 25/87 (28,74%) | 9/87 (10,34%) | 16/87 (18,39%) | 29/87 (33,33%) |
| PhoBERT | 82 | 27/82 (32,93%) | 7/82 (8,54%) | 11/82 (13,41%) | 31/82 (37,80%) |
| ViSoBERT | 83 | 19/83 (22,89%) | 4/83 (4,82%) | 3/83 (3,61%) | 26/83 (31,33%) |
| XLM-R | 82 | 14/82 (17,07%) | 3/82 (3,66%) | 5/82 (6,10%) | 21/82 (25,61%) |

MIX có ASR hợp lệ cao nhất và C đứng thứ hai trong từng mẫu. Đây là quan sát mô tả; chưa có kiểm định ưu thế hay đối chứng để tách lợi ích phối hợp khỏi việc thử nhiều kiểu chỉnh sửa.

Macro-F1 sau attack được tính với tổng trọng số một cho mỗi nguồn theo Mục 7. Điểm clean bằng 100% vì chỉ lấy mẫu câu được dự đoán đúng; không so trực tiếp với macro-F1 baseline trên toàn 6.680 câu test.

| Classifier | C | W | S | MIX |
|---|---:|---:|---:|---:|
| SVM | 70,22% | 89,75% | 81,69% | 65,42% |
| PhoBERT | 65,04% | 91,77% | 86,19% | 59,89% |
| ViSoBERT | 76,34% | 95,26% | 96,43% | 66,36% |
| XLM-R | 82,45% | 96,43% | 93,71% | 73,30% |

Chuyển giao chỉ xét nguồn đã có attack thành công hợp lệ ở model hàng, đồng thời model cột dự đoán đúng câu gốc. Một nguồn chuyển giao thành công nếu có ít nhất một biến thể hợp lệ làm model nhận dự đoán sai. Với MIX:

| Model bị attack ban đầu → Model nhận | SVM | PhoBERT | ViSoBERT | XLM-R |
|---|---:|---:|---:|---:|
| SVM | — | 13/18 (72,22%) | 6/15 (40,00%) | 8/18 (44,44%) |
| PhoBERT | 9/19 (47,37%) | — | 11/20 (55,00%) | 10/25 (40,00%) |
| ViSoBERT | 11/15 (73,33%) | 9/14 (64,29%) | — | 17/22 (77,27%) |
| XLM-R | 7/14 (50,00%) | 8/15 (53,33%) | 10/18 (55,56%) | — |

Mẫu số chuyển giao là 14–25 nguồn/cặp, không phải 90 nguồn ban đầu. Kết quả cho thấy lỗi có thể chuyển sang classifier khác, nhưng chưa đủ để xếp hạng robustness hay xác nhận cặp nào cao hơn về thống kê. Các CSV phân tích nằm trong `artifacts/annotations_test/analysis/`; dataset giữ 1.003 biến thể và tất cả 1.164 dòng nguồn gốc dưới `artifacts/adversarial_test/`.

## 7. Evaluation and Analysis

Với mỗi mô hình, $E_f$ là tập nguồn được dự đoán đúng và lấy mẫu ban đầu; $F$ là tập nguồn bị ít nhất 2/3 phiếu đánh SOURCE_LABEL_ERROR. Đặt $E_f^*=E_f\setminus F$. Với $A_i$ là pool đường trong đúng cấu hình mode/beam/Q/G:

$$
a_i = \mathbf{1}\left[\exists x' \in A_i:\ f(x') \ne y_i \land V_{\mathrm{valid}}(x_i,x',y_i) = 1\right].
$$

$$
\mathrm{ASR}_{\mathrm{valid}} = \frac{\sum_{i \in E_f^*} a_i}{|E_f^*|}.
$$

Mỗi nguồn đóng góp tối đa một thành công trong mỗi điều kiện. $V_{\mathrm{valid}}$ dùng ít nhất 2/3 YES cho đúng nguồn và toàn bộ đường; không truyền phiếu sang đường khác có cùng câu cuối. ASR thô dùng cùng $E_f^*$ nhưng bỏ điều kiện $V_{\mathrm{valid}}$. Thất bại và nguồn chưa có đường gây flip vẫn nằm trong mẫu số nếu không bị gắn cờ lỗi nhãn. Nguồn không gây flip chưa được audit nhãn, nên mẫu số hiện tại chưa được kiểm định đầy đủ.

Phân tích hiện tại báo cáo Fleiss κ kèm CI 95%, kích thước pool được chấp nhận và ASR trước/sau kiểm định theo ngưỡng 2/3. Các giá trị và dataset đã xuất dùng phiếu human-reviewed trước phân xử; chưa có nhãn phân xử cuối. Schema hợp lệ gộp không tách nguyên nhân từ chối do nghĩa, chế độ hay nhãn. Pool được chọn theo lỗi classifier không dùng để tính mức giảm macro-F1 toàn validation.

Tập test đối kháng giữ toàn bộ biến thể thành công hợp lệ theo Mục 4; ASR vẫn tính theo ID câu gốc và từng điều kiện attack, không đếm mỗi biến thể thành một lần attack thành công độc lập. Điểm trên tập hợp nhất được báo cáo theo classifier bị nhắm tới và khả năng chuyển giao; tập này được chọn theo lỗi của các classifier tham gia xây dựng, nên không dùng riêng điểm trên tập hợp nhất để suy luận thứ hạng robustness tổng quát.

Để đo hiệu năng trước/sau attack trên mẫu test 90 nguồn của từng classifier và điều kiện, thay mỗi câu gốc có attack thành công hợp lệ bằng toàn bộ $n_i$ biến thể tương ứng, mỗi biến thể mang trọng số $1/n_i$; nếu không có thì giữ câu gốc với trọng số 1. Đây không phải kết quả trên toàn bộ 6.680 câu test. Báo cáo macro-F1 và F1 theo lớp từ ma trận nhầm lẫn có trọng số, để mỗi ID câu gốc có tổng trọng số bằng 1 như ở bản clean. Cách tính điểm này không loại bớt biến thể khỏi dataset phát hành.

Phân tích đã thực hiện gồm ASR theo ngân sách validation, chênh lệch trước/sau kiểm định, độ đồng thuận, F1 có trọng số nguồn và ma trận chuyển giao. Chuyển giao được điều kiện hóa trên câu gốc mà model nhận dự đoán đúng; không xem lỗi đã có từ clean là thành công chuyển giao. Đối chứng sinh độc lập/ba nhánh riêng, phân tích nhiều seed và kiểm định ưu thế cho H1–H3 chưa thực hiện. Ứng viên sai chế độ không được chuyển sang nhóm khác để tính thành công.

Khoảng tin cậy đã tính chỉ dành cho agreement bằng bootstrap theo cụm source ID. Chưa có CI hoặc kiểm định ý nghĩa thống kê cho ASR, F1 hay chuyển giao, và chưa đánh giá biến thiên giữa seed. Nếu mở rộng, cần lấy cụm theo nguồn thay vì xem các biến thể hoặc prefix dùng chung trajectory là quan sát độc lập.

## 8. Conclusion

Đã hoàn thành baseline, chọn cấu hình trên validation, attack 90 câu test/classifier, human review toàn bộ pool gây flip và đánh giá chuyển giao. Test đạt Fleiss κ 0,750 cho nhãn và 0,594 cho hợp lệ; ngưỡng 2/3 giữ 1.003 biến thể từ 113 nguồn. ASR hợp lệ MIX là 25,61–37,80%; macro-F1 có trọng số nguồn sau MIX là 59,89–73,30%, từ clean 100% trên mẫu được chọn. Các biến thể MIX chuyển giao trên 40,00–77,27% nguồn đủ điều kiện tùy cặp classifier. Dataset và đường/điều kiện sinh đã được xuất. Các kết quả mang tính mô tả một seed, trước phân xử và không xác lập thứ hạng robustness tổng quát.

## Limitations

Baseline và attack hiện chỉ có một seed. Validation dùng 30 câu/model (108 nguồn riêng biệt), test dùng 90 câu/model (325 nguồn); nguồn và ngân sách giữa classifier khác nhau. Ba người kiểm tra gợi ý từ cùng GPT nên phiếu có thể chịu ảnh hưởng chung; Fleiss κ không xác nhận độ chính xác. Chưa phân xử; chỉ 62 nguồn validation và 177 nguồn test có đường gây flip được audit nhãn nguồn, còn nguồn không gây flip chưa được kiểm tra. CI chỉ có cho agreement theo cụm nguồn; chưa kiểm định ưu thế ASR/F1/chuyển giao hoặc biến thiên giữa seed. Mẫu số chuyển giao MIX chỉ 14–25 nguồn/cặp và được chọn có điều kiện. Bộ lọc W/S có thể chồng lấn; cột hợp lệ không tách nguyên nhân từ chối. Chưa có đối chứng sinh độc lập hoặc ba nhánh riêng để quy lợi ích cho phối hợp. Chọn cấu hình trên mẫu validation nhỏ có nguy cơ quá khớp; nhiều biến thể cùng nguồn và các prefix không độc lập. CSV chưa lưu đầy đủ revision và ngữ cảnh phiên Codex. Chưa có bằng chứng khái quát sang corpus mới hoặc model ngoài bốn classifier đã khảo sát.

## Ethics Statement

Dữ liệu chứa nội dung xúc phạm và đe dọa; cần bảo vệ người kiểm tra, cho phép bỏ qua mẫu gây khó chịu và công bố điều kiện tham gia/thù lao thực tế khi hoàn thiện bài. Quy trình dùng gợi ý GPT rồi người kiểm tra sửa trực tiếp, nên cần công bố hỗ trợ AI. Chia sẻ dữ liệu dẫn xuất tuân theo điều kiện ViHSD; nếu không được phân phối lại văn bản, cung cấp ID và mã tái dựng cho người có quyền truy cập. Tài nguyên nhằm đánh giá điểm yếu và hỗ trợ cải thiện hệ thống phát hiện nội dung độc hại.

## References

1. Luu et al. 2021. [A Large-Scale Dataset for Hate Speech Detection on Vietnamese Social Media Texts](https://arxiv.org/abs/2103.11528).
2. Li et al. 2019. [TextBugger: Generating Adversarial Text Against Real-world Applications](https://www.ndss-symposium.org/ndss-paper/textbugger-generating-adversarial-text-against-real-world-applications/). NDSS.
3. Jin et al. 2020. [Is BERT Really Robust? A Strong Baseline for Natural Language Attack on Text Classification and Entailment](https://ojs.aaai.org/index.php/AAAI/article/view/6311). AAAI.
4. Li et al. 2020. [BERT-ATTACK: Adversarial Attack Against BERT Using BERT](https://aclanthology.org/2020.emnlp-main.500/). EMNLP.
5. Ni et al. 2024. [Fraud's Bargain Attack: Generating Adversarial Text Samples via Word Manipulation Process](https://doi.org/10.1109/TKDE.2024.3349708). TKDE.
6. Przybyła et al. 2025. [Attacking Misinformation Detection Using Adversarial Examples Generated by Language Models](https://aclanthology.org/2025.emnlp-main.1405/). EMNLP.
7. Morris et al. 2020. [TextAttack: A Framework for Adversarial Attacks, Data Augmentation, and Adversarial Training in NLP](https://aclanthology.org/2020.emnlp-demos.16/). EMNLP, System Demonstrations.
8. Morris et al. 2020. [Reevaluating Adversarial Examples in Natural Language](https://aclanthology.org/2020.findings-emnlp.341/). Findings of EMNLP.
9. Lent. 2025. [Beyond Weaponization: NLP Security for Medium and Lower-Resourced Languages in Their Own Right](https://arxiv.org/abs/2507.03473). Preprint.
10. Nguyen and Nguyen. 2020. [PhoBERT: Pre-trained Language Models for Vietnamese](https://aclanthology.org/2020.findings-emnlp.92/). Findings of EMNLP.
11. Nguyen et al. 2023. [ViSoBERT: A Pre-Trained Language Model for Vietnamese Social Media Text Processing](https://aclanthology.org/2023.emnlp-main.315/). EMNLP.
12. Conneau et al. 2020. [Unsupervised Cross-lingual Representation Learning at Scale](https://aclanthology.org/2020.acl-main.747/). ACL.
13. Xu et al. 2024. [An LLM can Fool Itself: A Prompt-Based Adversarial Attack](https://openreview.net/pdf?id=VVgGbB9TNV). ICLR. [Mã nguồn PromptAttack](https://github.com/GodXuxilie/PromptAttack).

14. Fang et al. 2025. [Your Language Model Can Secretly Write Like Humans: Contrastive Paraphrase Attacks on LLM-Generated Text Detectors](https://aclanthology.org/2025.emnlp-main.433/). EMNLP.
15. Qwen Team. 2025. [Qwen3-14B model card và cấu hình non-thinking](https://huggingface.co/Qwen/Qwen3-14B); [Qwen3-8B dùng trong pilot trước](https://huggingface.co/Qwen/Qwen3-8B); [mô tả hỗ trợ đa ngôn ngữ Qwen3](https://qwenlm.github.io/blog/qwen3/). Tài liệu model chính thức.
16. Le et al. 2022. [Perturbations in the Wild: Leveraging Human-Written Text Perturbations for Realistic Adversarial Attack and Defense](https://aclanthology.org/2022.findings-acl.232/). Findings of ACL.
17. Pham et al. 2013. [Vietnamese Text Accent Restoration with Statistical Machine Translation](https://aclanthology.org/Y13-1044/). PACLIC; tài liệu ngôn ngữ học tính toán về nhập nhằng khi bỏ dấu, không phải paper attack.

18. Qwen Team. [Qwen3.5-9B model card](https://huggingface.co/Qwen/Qwen3.5-9B). Checkpoint judge thứ nhất của pilot cũ; khác checkpoint sinh attack (Qwen3-8B ở pilot trước, Qwen3-14B ở lượt chạy lại).
19. AI Singapore. [Llama-SEA-LION-v3.5-8B-R model card](https://huggingface.co/aisingapore/Llama-SEA-LION-v3.5-8B-R). Checkpoint judge thứ hai của pilot cũ và cấu hình `thinking_mode`.
20. Google DeepMind. [Gemma 4 12B IT model card](https://huggingface.co/google/gemma-4-12B-it). Judge trong các bộ ba đã ngừng sử dụng; NF4 là lựa chọn triển khai.

21. Mo et al. 2024. [C-ICL: Contrastive In-context Learning for Information Extraction](https://aclanthology.org/2024.findings-emnlp.590/). Findings of EMNLP. Tiền lệ dùng ví dụ đúng/sai có đánh dấu; khác tác vụ sinh attack.

22. Röttger et al. 2021. [HateCheck: Functional Tests for Hate Speech Detection Models](https://aclanthology.org/2021.acl-long.4/). ACL Main.
23. Vidgen et al. 2021. [Learning from the Worst: Dynamically Generated Datasets to Improve Online Hate Detection](https://aclanthology.org/2021.acl-long.132/). ACL Main.
24. Bavaresco et al. 2025. [LLMs instead of Human Judges? A Large Scale Empirical Study across 20 NLP Evaluation Tasks](https://aclanthology.org/2025.acl-short.20/). ACL, Short Papers.
25. Kulikov et al. 2026. [FactRot: Auditing Typed Fact Survival Under Iterative LLM Rewriting](https://aclanthology.org/2026.emnlp-main.2472v2.pdf). EMNLP Main, bản sửa thứ hai.

26. Mistral AI. [Ministral 3 14B Instruct BF16 model card](https://huggingface.co/mistralai/Ministral-3-14B-Instruct-2512-BF16). Judge của bộ ba đã ngừng sử dụng trên pool 14B.
27. DAMO-NLP-SG. [SeaLLM-7B-v2.5 model card](https://huggingface.co/SeaLLMs/SeaLLM-7B-v2.5); Nguyen et al. 2024. [SeaLLMs — Large Language Models for Southeast Asia](https://aclanthology.org/2024.acl-demos.28/). ACL System Demonstrations. Judge thứ ba của bộ đã ngừng sử dụng; benchmark tiếng Việt không xác lập độ chính xác judge ViHSD.

28. Artstein and Poesio. 2008. [Survey Article: Inter-Coder Agreement for Computational Linguistics](https://aclanthology.org/J08-4004/). Computational Linguistics, 34(4):555–596.
29. Wang et al. 2024. [Human-LLM Collaborative Annotation Through Effective Verification of LLM Labels](https://doi.org/10.1145/3613904.3641960). CHI.
