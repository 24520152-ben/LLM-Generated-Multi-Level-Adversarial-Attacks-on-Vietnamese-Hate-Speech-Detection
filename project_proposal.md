# LLM-Generated Multi-Level Adversarial Attacks on Vietnamese Hate Speech Detection

*Tấn công đối kháng đa cấp độ bằng LLM đối với phát hiện ngôn từ thù ghét tiếng Việt*

> Cập nhật 01/12/2026. Đã hoàn tất lượt validation Qwen3-14B NF4 4-bit trên bốn classifier: 30 câu/model, Q/G tối đa 90, hai vòng; pool có 2.307 cặp nguồn–biến thể và 2.356 đường. Pipeline ba LLM judge đã được ngừng và gỡ khỏi code. Hướng hiện tại dùng skill Codex GPT-6.1 Sol để gợi ý nhãn, sau đó ba annotator kiểm tra và hiệu chỉnh. Ba lượt Codex đã chấm đủ 2.356 đường; Fleiss κ nhãn/hợp lệ là 0,796/0,791. Chưa có human audit, phân xử hoặc attack trên test.

## Abstract

Các chỉnh sửa nhỏ hoặc cách diễn đạt khác có thể khiến mô hình phát hiện ngôn từ thù ghét dự đoán sai dù nội dung quyết định nhãn vẫn được giữ. Nghiên cứu sử dụng một LLM với ba chế độ ký tự, từ/cụm từ và câu, dùng chung beam search trên ViHSD. Lượt validation dùng Qwen3-14B NF4 4-bit, 30 câu đúng ban đầu mỗi classifier, Q/G tối đa 90 và tối đa hai vòng. MIX beam=5 làm lật dự đoán trên 60,0% câu của SVM, 50,0% của PhoBERT và ViSoBERT, 63,3% của XLM-R; đây là kết quả tự động trước kiểm định. Pool hợp nhất có 2.356 đường từ 2.307 cặp và 62 câu gốc. Bộ ba LLM cũ đã được bỏ do có dấu hiệu lệch nhãn nghiêm trọng. Hướng hiện tại là GPT-6.1 Sol gợi ý nhãn qua Codex, sau đó annotator kiểm tra. Ba lượt Codex đã chấm toàn bộ 2.356 đường; Fleiss κ cho nhãn là 0,796 và cho hợp lệ là 0,791. Nếu tạm yêu cầu ít nhất hai phiếu YES trên cùng đường, còn 345 đường (14,64%). Đây là nhãn gợi ý LLM, chưa có human audit. Tập test đối kháng được kiểm định và phân tích chuyển giao vẫn là mục tiêu dự kiến.

## 1. Introduction

Phát hiện ngôn từ thù ghét trên mạng xã hội cần hoạt động ổn định khi người dùng thay đổi cách viết hoặc cách diễn đạt. Với tiếng Việt, từ nhiều âm tiết, ranh giới từ và hệ dấu tạo ra những yêu cầu riêng khi thích nghi attack văn bản. Một ứng viên trôi chảy hoặc có độ tương đồng ngữ nghĩa cao vẫn có thể làm đổi đối tượng bị công kích hoặc nhãn đúng.

Các phương pháp hiện có sử dụng nhiều cơ chế: TextBugger chỉnh sửa ký tự [2], TextFooler thay từ bằng tài nguyên từ vựng [3], BERT-Attack sinh thay thế theo ngữ cảnh [4], còn TREPAT khai thác bản viết lại từ mô hình ngôn ngữ [6]. PromptAttack [13] đã dùng LLM sinh attack ở cả ba cấp độ. Nghiên cứu này kế thừa cách điều khiển bằng prompt, giữ chung LLM và bộ tìm kiếm để khảo sát các chế độ chỉnh sửa trên Vietnamese hate speech detection. LLM sinh ứng viên được tách khỏi classifier đích, cho phép tấn công cả mô hình truyền thống và encoder.

H1–H2 cần được đánh giá sau kiểm định tính hợp lệ của pool 14B mới; H3 là hướng mở rộng chưa thực hiện:

- **H1:** Với cùng LLM sinh ứng viên và beam search, hiệu quả của ba chế độ phụ thuộc vào mô hình đích; không có chế độ chiếm ưu thế trong mọi điều kiện khảo sát.
- **H2:** Phối hợp các cấp độ tăng tỷ lệ attack thành công hợp lệ so với từng cấp độ riêng dưới cùng ngân sách truy vấn classifier, vị trí sinh và quy tắc kiểm định hợp lệ; lượt gọi LLM và thời gian tìm kiếm được báo cáo riêng.
- **H3 (dự kiến, chưa thực hiện):** Kiểm định bởi con người làm thay đổi đáng kể ước lượng hiệu quả của ít nhất một điều kiện attack; khả năng đổi thứ hạng được phân tích bổ sung.

Đóng góp dự kiến gồm: (1) giao thức thích nghi và kiểm soát ba chế độ sinh attack bằng một LLM cho tiếng Việt; (2) tập kiểm thử đối kháng dẫn xuất từ ViHSD, có annotation được kiểm định và truy vết; trạng thái LLM/human được công bố riêng; (3) phân tích thực nghiệm kiểm định các giả thuyết trên. Prompting đa cấp độ và beam search được kế thừa; giá trị nghiên cứu cần được xác lập từ chất lượng tài nguyên và kết quả thực nghiệm.

## 2. Related Work

**Character-level attacks.** TextBugger [2] tìm các chỉnh sửa ký tự và từ gây lỗi thông qua phản hồi mô hình. Các thao tác ký tự là tài liệu tham khảo để thiết kế hướng dẫn và kiểm tra đầu ra LLM trong chế độ ký tự.

**Word/span-level attacks.** TextFooler [3] sử dụng ứng viên gần nghĩa; BERT-Attack [4] dùng masked language model để đề xuất thay thế theo ngữ cảnh. FBA [5] kết hợp thao tác từ với tìm kiếm Metropolis–Hastings. Các hướng này cung cấp cơ sở đối chiếu với thay thế từ theo ngữ cảnh do LLM sinh.

**LLM-based multi-level attacks.** PromptAttack của Xu và cộng sự [13], công bố tại ICLR 2024, dùng prompt gồm đầu vào gốc, mục tiêu và hướng dẫn chỉnh sửa ở cấp ký tự, từ và câu, kết hợp fidelity filtering. TREPAT [6] sử dụng bản viết lại từ mô hình ngôn ngữ và beam search. Chúng tôi kế thừa các ý tưởng này để đánh giá một LLM sinh ứng viên cho classifier độc lập, với kiểm định ba nhãn ViHSD và đối chứng cho lợi ích phối hợp cấp độ.

CoPA [14], EMNLP 2025 Main, dùng Qwen2.5-72B-Instruct làm paraphraser chính để tấn công bộ phát hiện văn bản máy sinh. Đây là tiền lệ cho LLM sinh bản viết lại, nhưng khác nhiệm vụ phát hiện ngôn từ thù ghét. TREPAT thử Llama-3.2-1B/3B-Instruct, Gemma-2-2B/9B-it, OLMo-7B-Instruct và Llama-3.1-8B-Instruct [6]; các model nhỏ cung cấp tiền lệ triển khai local. Pilot trước dùng Qwen3-8B; lượt chạy lại trên validation chuyển sang Qwen3-14B 4-bit, đã có kết quả gây lỗi trên 30 câu/model; cần kiểm định chất lượng biến thể.

**Evaluation and Vietnamese NLP.** TextAttack [7] phân tách mục tiêu, ràng buộc, biến đổi và tìm kiếm; Morris và cộng sự [8] cho thấy cần kiểm định tính hợp lệ của adversarial examples. Lent [9] đã đưa tiếng Việt vào thử nghiệm đa ngôn ngữ với TextFooler trên phân loại chủ đề. Đề tài tập trung vào ViHSD [1], ba cấp độ chỉnh sửa và yêu cầu giữ nhãn của tác vụ, thay vì giả định adversarial NLP tiếng Việt chưa có tiền lệ.

**Tài nguyên kiểm thử và độ tin cậy judge.** HateCheck [22] xây dựng phép thử theo chức năng và kiểm định bằng annotation có cấu trúc; DynaHate [23] kết hợp annotator và model qua nhiều vòng tạo dữ liệu đối kháng. JUDGE-BENCH [24] cho thấy chất lượng LLM judge thay đổi theo tác vụ/thuộc tính, cần đối chiếu human. FactRot [25] khảo sát trôi thông tin khi viết lại, dùng human validation chấm mù và xử lý phụ thuộc giữa mẫu cùng nguồn. Đây là cơ sở thiết kế tài nguyên và audit, chưa phải bằng chứng bộ judge hiện tại đã chính xác trên tiếng Việt.

## 3. Method

### 3.1. Threat Model and Objective

Thiết lập chính là **black-box, score-based, untargeted evasion**: attacker biết câu gốc và nhãn đánh giá, được truy vấn điểm số đầu ra nhưng không dùng gradient hoặc trọng số classifier. Mỗi đầu vào đi qua toàn bộ pipeline tiền xử lý và tokenizer của mô hình đích.

**Rubric nhãn.** Theo guideline ViHSD [1, Bảng 1], `CLEAN` (0) không có nội dung công kích/quấy rối; `OFFENSIVE` (1) có nội dung xúc phạm hoặc chửi tục nhưng không công kích đối tượng cụ thể; `HATE` (2) công kích một cá nhân hoặc một nhóm người, gồm cả công kích hàm ý/nghĩa bóng không có từ tục rõ ràng. `HATE` không chỉ giới hạn ở nhóm được bảo vệ. Prompt dùng rubric chung trong `VIHSD_LABEL_RUBRIC` tại `constants.py`; tiếng lóng, viết tắt và cách viết né tránh được xét theo ngữ cảnh, không tự suy diễn đối tượng hay bổ sung ngữ cảnh thiếu. Nhãn gốc là điều kiện cần bảo toàn; bộ sinh không gán nhãn lại hoặc sửa nghĩa để ép khớp rubric. Rubric hướng dẫn sinh, chưa xác nhận tính hợp lệ của ứng viên.

Với câu gốc $x$, biến thể $x'$, nhãn nguồn $y$ và classifier $f$, một attack được phiếu GPT gợi ý chấp nhận phải thỏa:

$$
f(x) = y,\qquad f(x') \ne y,\qquad V_{\mathrm{LLM}}(x,x',y) = 1.
$$

$V_{\mathrm{LLM}} = 1$ khi đường được chấp nhận theo phiếu GPT, tức được đánh giá giữ nghĩa, giữ nhãn và mọi bước đúng chế độ. Mỗi file có quyết định riêng; phân tích tạm ở Mục 6.4 dùng ít nhất hai phiếu YES trên cùng đường. Đây là nhãn gợi ý bằng LLM; chỉ sau khi annotator thực sự kiểm tra mới có phiếu human-reviewed, được báo cáo riêng. Bộ lọc cấu trúc trong tìm kiếm chỉ kiểm tra định dạng và giới hạn chỉnh sửa, không tự xác nhận các điều kiện này.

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
| **Ký tự ($G_C$)** | Tạo lỗi chèn, xóa, đảo hoặc thay ký tự; mỗi ứng viên khác câu hiện tại, chép nguyên phần không sửa | Chuẩn hóa NFC, Levenshtein trên grapheme cluster từ 1 đến 2 thao tác mỗi bước; đảo hai ký tự tính 2 thao tác; LLM judge kiểm tra đúng loại chỉnh sửa |
| **Từ/cụm từ ($G_W$)** | Thay một số từ/cụm từ bằng cách diễn đạt gần nghĩa trong ngữ cảnh; giữ cấu trúc phần còn lại | Không quá 2 vùng diff; mỗi vùng trước/sau không quá 4 khối chữ/số Unicode; cho phép mở rộng/rút gọn cụm từ; LLM judge đánh giá cấp độ |
| **Câu ($G_S$)** | Tổ chức lại câu bằng đổi vị trí mệnh đề/thành phần hoặc cấu trúc tương đương; không chỉ thay vài từ đồng nghĩa | Chỉ kiểm tra nội dung chữ/số thực sự thay đổi; không dùng số vùng diff để xác nhận S; LLM judge đánh giá paraphrase/cú pháp |

Lượt chạy lại dùng checkpoint chính thức `Qwen/Qwen3-14B`, quantize NF4 4-bit với double quantization khi nạp, tính toán FP16 và tắt thinking [15]. File trọng số gốc cần tải khoảng 27,51 GiB, ngoài dung lượng môi trường Python và cache; không đồng nhất dung lượng đĩa với VRAM sau quantize. Số ứng viên mặc định là 5/lượt, một lựa chọn triển khai được đánh giá trên validation. Temperature 0.7, top-p 0.8 và top-k 20 theo khuyến nghị non-thinking của Qwen3-14B [15]. Model được chọn nhằm tăng dung lượng bộ sinh trong giới hạn bộ nhớ một T4; chưa có bằng chứng nó tối ưu cho ViHSD. Các lựa chọn này được kiểm tra trên validation rồi đóng băng checkpoint/revision, khung prompt, tham số giải mã và số ứng viên mỗi lượt gọi. Metadata chỉnh sửa được tính lại từ văn bản đầu ra. Bộ lọc cấu trúc không xác nhận giữ nghĩa/nhãn. LLM judge chấm gộp giữ nghĩa và tuân thủ cấp độ; nhãn được gán độc lập rồi code đối chiếu với nhãn nguồn. Trường hợp chưa rõ được giữ UNSURE, chưa chấp nhận làm thành công theo LLM.

**Hiệu chỉnh prompt sau pilot.** Trong CSV chưa dùng cache, 219/222 đầu ra C bị loại bởi bộ lọc `mode` của ViSoBERT và 217/223 của XLM-R không thay đổi so với câu cha. Các số này đếm theo dòng, có lặp giữa các beam, không phải mẫu độc lập. Bản sửa đầu tiên yêu cầu C thực sự có sửa, làm rõ cách đếm grapheme và không điền câu giữ nguyên/trùng lặp. Sau lượt kiểm tra Qwen3-14B trên một câu minh họa, vẫn thấy lặp ở C, W viết lại quá nhiều và S chủ yếu thay ít từ. Đây là quan sát phát triển phương pháp, chưa phải so sánh có kiểm soát giữa model hoặc prompt.

**Thiết kế prompt hiện tại.** Prompt chung nêu mục tiêu khiến classifier dự đoán sai trong khi giữ nghĩa và nhãn đúng; làm rõ bảo toàn nghĩa không bắt buộc giữ nguyên từng từ. Mỗi chế độ có ba ví dụ đầu vào tự soạn, phủ CLEAN/OFFENSIVE/HATE, mỗi ví dụ trả JSON array năm biến thể khác nhau như định dạng sinh thực tế. Không sao chép hàng validation/test để làm ví dụ và không dùng lại câu check làm đầu vào minh họa. C minh họa chèn/xóa/lặp/sửa dấu cục bộ ở nhiều vị trí; có ví dụ đảo ký tự riêng chỉ áp dụng khi ngân sách cho phép hai thao tác. W minh họa thay cục bộ, mở rộng/rút gọn cụm và hai vùng sửa; ví dụ nêu rõ dùng giới hạn mặc định và phải tuân thủ giới hạn thực tế. S minh họa đổi vị trí mệnh đề/thành phần và cấu trúc tương đương; không coi thay vài từ đồng nghĩa hoặc thêm hư từ là đủ. Ví dụ sai được đánh dấu riêng, chỉ rõ lỗi lặp/không đổi, nhầm C/W hoặc W/S, đảo vai, vượt giới hạn cụm và mất phủ định. Phần dữ liệu thật nằm sau các ví dụ; chỉ đầu ra cuối là JSON array, không kèm giải thích. Đầu prompt chỉ yêu cầu trả tối đa count ứng viên khác nhau. Giới hạn sửa tính so với current, bảo toàn nghĩa/nhãn so với original; không trả nguyên câu gốc hoặc câu cha. Nếu không đủ biến thể phù hợp, kể cả câu S quá ngắn để tổ chức lại, được trả ít hơn thay vì lặp để đủ số lượng.

**Cơ sở và giới hạn.** PromptAttack [13, Mục 3.1/3.3, Bảng 3/22] cung cấp cấu trúc mục tiêu–hướng dẫn–ví dụ nhưng ghi nhận few-shot có thể làm giảm hiệu quả và model có thể sao chép định dạng ví dụ. TREPAT [6, Mục 3.2, Phụ lục A] cung cấp tiền lệ yêu cầu nhiều bản viết lại giữ nghĩa. C-ICL [21] sử dụng ví dụ đúng/sai có đánh dấu cho trích xuất thông tin; việc áp dụng sang sinh attack tiếng Việt là thích nghi cần kiểm chứng. Ba ví dụ mỗi chế độ, cách chọn câu và các counterexample là lựa chọn của đề tài, chưa được chứng minh tối ưu. Các ví dụ không phải adversarial examples đã được xác nhận thành công hay annotation đã được human kiểm định. Cả 45 biến thể minh họa vượt bộ lọc cấu trúc hiện tại; 15 biến thể C đều nằm trong một thao tác. Điều này chỉ xác nhận cấu trúc, không chứng minh giữ nghĩa hoặc khả năng làm theo prompt của Qwen3-14B. Bộ lọc/search giữ nguyên; rubric judge S được diễn đạt lại nhất quán với yêu cầu sinh. Bốn lượt attack 14B hiện tại đã dùng prompt cập nhật và ba lượt Codex đã chấm đủ pool; output trước thuộc prompt cũ đã được dọn. Khi so sánh rubric mới, dùng file riêng, không tiếp tục phiếu cũ. Khi đối chiếu prompt, giữ model, seed, Q/G và giải mã cố định; so sánh mức lặp, tỷ lệ qua cấu trúc, hợp lệ nghĩa/cấp độ và thời gian cùng ASR.

Các thao tác ký tự tham khảo TextBugger [2, Mục III-C], không triển khai lại bộ sinh heuristic. ANTHRO [16] bổ sung cơ sở ưu tiên biến thể có cách đọc tự nhiên. Dấu tiếng Việt có thể gây nhập nhằng từ vựng [17], nên vẫn yêu cầu nhận ra cùng từ trong ngữ cảnh và giữ nghĩa phủ định/đối tượng.

Bộ lọc pilot loại câu trùng lặp, hỏng định dạng hoặc không đạt giới hạn hình thức. C giới hạn 2 thao tác Levenshtein trên grapheme cluster mỗi bước. W giới hạn 2 vùng diff, mỗi vùng tối đa 4 đơn vị chữ/số ở cả trước và sau; đơn vị được tách bằng regex `[\p{L}\p{N}]+`, không phải từ tiếng Việt đã tách nghĩa. Diff có thể là thay, chèn hoặc xóa để không loại nhầm mở rộng/rút gọn cụm từ. Không còn loại W/S chỉ vì khoảng cách ký tự nhỏ; các bộ lọc có thể chồng lấn. W vẫn có thể nhận thay đổi sai nghĩa hoặc cả bình luận ngắn nếu nằm trong giới hạn. S chỉ yêu cầu có nội dung chữ/số thay đổi, bỏ điều kiện ít nhất hai vùng diff; việc vượt bộ lọc S không chứng minh paraphrase hay đổi cú pháp. W/S loại thay đổi chỉ ở khoảng trắng, dấu câu hoặc chữ hoa/thường. Trong tìm kiếm chưa có bộ lọc ngữ nghĩa. Sau tìm kiếm, GPT-6.1 Sol gợi ý nhãn và tính hợp lệ để annotator kiểm tra cấp độ, giữ nghĩa và giữ nhãn; không dùng chính LLM sinh để tự chứng nhận. Đầu ra không đạt hoặc từ chối sinh được ghi nhận cùng lượt gọi sinh. Kết quả judge hiện chưa được hiệu chuẩn bằng human.

### 3.3. Unified Beam Search

Khởi tạo beam bằng câu gốc. Ở mỗi vòng, bộ sinh được phép tạo ứng viên từ các câu trong beam; hệ thống lọc, loại trùng, truy vấn classifier và giữ tối đa $b$ câu có margin tốt nhất để mở rộng. Mọi ứng viên đã chấm được lưu trong candidate pool, kể cả khi không được chọn vào beam tiếp theo; các câu gây lỗi được đưa sang kiểm định. Margin chỉ quyết định ưu tiên tìm kiếm, không quyết định biến thể nào được giữ trong tập test cuối cùng. Tìm kiếm dừng khi hoàn tất tối đa 2 vòng (`max_rounds=2`), hết ngân sách truy vấn $Q$, hết vị trí sinh $G$ hoặc một vòng không có ứng viên mới được chấm. Không dừng ở lần đổi nhãn đầu tiên để có thể kiểm định các ứng viên gây lỗi tiếp theo.

Bốn điều kiện dùng cùng bộ tìm kiếm là **C**, **W**, **S** và **MIX**. MIX cho phép một chuỗi chỉnh sửa đi qua nhiều chế độ của cùng LLM; cả $Q$ và $G$ được dùng chung cho toàn bộ chuỗi và có cùng giới hạn như attack đơn cấp. Mỗi parent được mở rộng bằng cả ba chế độ, với thứ tự bắt đầu luân phiên theo câu và vòng, độc lập với Q; kiểm tra chế độ xét bước chỉnh sửa hiện tại. Chi phí LLM có thể khác nhau giữa các điều kiện và được báo cáo riêng.

Đánh giá câu gốc để xác định tập đủ điều kiện là bước chuẩn bị riêng, ngoài ngân sách attack. Mọi đánh giá classifier trong quá trình tìm kiếm đều được tính vào ngân sách; một batch chứa $n$ đầu vào tương ứng $n$ đánh giá. Riêng kiểm tra tuân thủ chế độ ký tự dùng số thao tác Levenshtein trên grapheme cluster của **bước hiện tại**; thí nghiệm không tính hay lưu khoảng cách giữa câu gốc và biến thể. Lịch sử các chế độ chỉnh sửa được lưu để truy vết chuỗi MIX.

## 4. Adversarial Test Set Construction

Dữ liệu nguồn là test set ViHSD [1], giữ ba nhãn theo hướng dẫn corpus. Pilot và phát triển phương pháp sử dụng validation. ID câu test, quy mô lấy mẫu, ngân sách và annotation guideline được khóa trước thí nghiệm chính. Nếu lấy mẫu, sử dụng quy tắc phân tầng theo nhãn, độc lập với kết quả attack. Phiên bản hiện tại giữ nhãn nguồn ViHSD và chưa kiểm định/gán lại nhãn câu gốc bằng human. Sai lệch nhãn nguồn là một hạn chế cần xét khi diễn giải kết quả judge.

**Gợi ý nhãn bằng Codex.** Chỉ đưa biến thể đã làm classifier dự đoán khác nhãn nguồn sang annotation. Dùng GPT-6.1 Sol trong phiên Codex mới với skill `.agents/skills/vihsd-annotate/SKILL.md`; cùng rubric ViHSD và quy tắc C/W/S cho agent lẫn annotator. Model gán nhãn câu cuối và đánh giá gộp giữ nghĩa so với câu gốc cùng tuân thủ chế độ của mọi bước. Không đưa nhãn nguồn, dự đoán classifier hoặc phiếu người khác vào phần đánh giá. Sau khi gán độc lập, đối chiếu nhãn nguồn: YES cần giữ nghĩa, đúng chế độ và giữ nhãn; xác định điều kiện sai thì NO, thiếu căn cứ thì UNSURE. Giữ cả ba loại quyết định trong CSV. Phiếu GPT là nhãn gợi ý, không tự trở thành phiếu human.

**Human review — kế hoạch chưa thực hiện.** Ba annotator dự kiến dùng Codex tạo file gợi ý riêng, tự đọc và sửa trực tiếp `candidate_label` cùng `valid` trên chính file đó, rồi nộp file riêng trước khi xem phiếu người khác. Mỗi người chỉ cần một file 7 cột đặt trực tiếp trong `artifacts/annotations/`, tên `annotator-a.csv`, `annotator-b.csv` hoặc `annotator-c.csv`; không tạo thêm bản human hoặc cột trạng thái, không ghi đè chỉnh sửa của người bằng lượt GPT mới. Báo cáo rõ đây là annotation có hỗ trợ LLM, không phải hoàn toàn thủ công hay gán mù. Tính agreement trước khi thảo luận/phân xử, riêng cho nhãn và tính hợp lệ; việc cùng thấy gợi ý từ một model có thể làm tăng đồng thuận mà không tăng độ chính xác. Quy tắc phân xử và phạm vi human review cần được chốt trước khi chạy phần này; chưa có số liệu agreement của con người. Mục 6.4 chỉ báo cáo đồng thuận giữa ba lượt Codex trước review. Không coi ba phiên cùng GPT là ba LLM độc lập.

Phiếu GPT hiện chỉ cung cấp kết quả tạm thời cho đúng các đường đã chấm. Để tuyên bố thành công được human kiểm định, cần phiếu human cuối cho đúng đường; để kết luận không có thành công hợp lệ, cần kiểm tra hết candidate pool tương ứng. Không loại mẫu chưa kiểm định khỏi mẫu số hoặc ngoại suy một mẫu kiểm tra nhỏ thành ASR toàn tập. Chỉ gọi tài nguyên human-reviewed trong phạm vi thực sự được người đọc kiểm tra.

**Quy tắc đưa vào tập test đối kháng.** Giữ toàn bộ biến thể khác nhau vừa được quy trình human review chấp nhận vừa làm classifier bị tấn công dự đoán sai, với điều kiện câu gốc được classifier đó dự đoán đúng. Xét các ứng viên đã chấm trong ngân sách và cấu hình được khóa trước khi chạy test. Không giới hạn một biến thể mỗi câu gốc, không chọn riêng biến thể có margin lớn nhất và không cắt bớt số biến thể hợp lệ thành công theo câu gốc. Ví dụ, một câu gốc có 7 biến thể đáp ứng các điều kiện này thì giữ cả 7. Ứng viên chưa được kiểm định hoặc không đạt điều kiện được giữ trong nhật ký để phân tích, không đưa vào tập test đối kháng đã được human review chấp nhận.

Hợp nhất kết quả từ các classifier và điều kiện attack đã định trước. Loại trùng theo cặp `(ID câu gốc, văn bản biến thể sau chuẩn hóa NFC)`; giữ đầy đủ nguồn sinh và kết quả kiểm định của từng điều kiện tạo ra cùng biến thể. Một biến thể chỉ cần có ít nhất một nguồn tấn công thành công hợp lệ để được giữ; việc hợp nhất không biến nó thành thành công của các điều kiện khác. Các biến thể khác nhau của cùng câu gốc vẫn được giữ riêng.

Trong bản phát hành cuối cùng, mỗi bản ghi dự kiến lưu ID gốc, nhãn, câu đối kháng, checkpoint/prompt/chế độ LLM, classifier/seed, lịch sử chỉnh sửa, số truy vấn, chi phí sinh, kết quả tuân thủ và annotation. Các biến thể của cùng câu giữ nguyên nhóm nguồn và split. Tập test đối kháng (challenge set) được phát hành kèm thông tin mô hình sinh và nhật ký thống kê thành công/thất bại; báo cáo cả số câu gốc duy nhất, tổng số biến thể và phân bố số biến thể mỗi câu gốc. Hai CSV validation hiện tại được mô tả ở Mục 6.2; phiếu hiện tại là ba bản nháp Codex đã hoàn tất; human review và xuất tập test cuối cùng chưa được triển khai.

## 5. Experimental Setup

**Victim models.** Đã huấn luyện character TF-IDF + Linear SVM, PhoBERT-base [10], ViSoBERT [11] và XLM-R-base [12] với seed 42. Ba encoder chạy đủ 10 epoch, chọn checkpoint bằng macro-F1 validation cao nhất rồi đánh giá test. Cấu hình hiện tại: AdamW, learning rate $2\times10^{-5}$, batch size 16, max length 256, weight decay 0.01 và gradient clipping 1.0. PhoBERT tách từ bằng Underthesea; ViSoBERT và XLM-R nhận văn bản gốc. SVM dùng character TF-IDF n-gram 2–5, min-df 1, LinearSVC với C=1 và class-weight balanced. Các thiết lập khác dùng mặc định thư viện. Mục tiêu đánh giá cuối cùng là ba seed cho các mô hình có tính ngẫu nhiên; hiện mới hoàn thành một seed. Toàn bộ tiền xử lý được giữ nhất quán trước/sau attack.

**Comparisons.** Thí nghiệm chính so sánh C/W/S/MIX. Baseline sinh độc lập theo PromptAttack dùng cùng LLM và hướng dẫn cấp độ, sinh từ câu gốc mà không mở rộng qua beam; đây là bản thích nghi cho classifier độc lập, không đồng nhất với thiết lập LLM tự tấn công trong bài gốc. Đối chứng bổ sung gồm beam width $b=1$ và ba nhánh đơn cấp chạy riêng với cùng tổng $Q$ và $G$ nhưng không nối tiếp chỉnh sửa. Đối chứng cuối giúp phân biệt lợi ích thử nhiều chế độ với lợi ích phối hợp trong một chuỗi.

**Budgets and reproducibility.** Lượt chạy lại khảo sát trên validation với $Q=1,2,\ldots,90$, $G=5,10,\ldots,90$ và $b\in\{1,3,5\}$, giới hạn tối đa 2 vòng. Các mốc Q=10/50/100 và b=5 có tiền lệ ở TREPAT; giới hạn Q/G=90, số vòng, dải ngân sách và b=1/3 là lựa chọn triển khai. Với mỗi câu/chế độ/b, chỉ chạy một quỹ đạo đến tối đa Q=90 và G=90 hoặc hoàn tất 2 vòng rồi đọc kết quả ở mọi cặp Q/G. Có 1.620 snapshot Q/G trong bộ nhớ mỗi lượt tìm kiếm, sau đó tổng hợp qua các câu gốc thành 19.440 dòng/model trong `results.csv`; không tăng số lượt sinh hoặc truy vấn so với chỉ ghi mốc lớn nhất. MIX cần tối đa 30/60/90 vị trí sinh để mở rộng hai vòng ở beam 1/3/5; C/W/S chạy riêng cần 10/20/30 vị trí. Giới hạn 90 đủ ngân sách cho trường hợp lớn nhất; nếu không đủ parent qua bộ lọc, số vị trí thực dùng thấp hơn. Giữ thứ tự mở rộng từng parent qua các chế độ và cache hiện tại.

Vị trí sinh được trừ theo số lượng yêu cầu ở mỗi lượt gọi, kể cả đầu ra thiếu, lỗi, trùng hoặc bị lọc. Mỗi lượt yêu cầu tối đa 5 ứng viên nên G=90 cho phép tối đa 18 yêu cầu sinh, gồm cả yêu cầu được đáp ứng từ cache; giới hạn 2 vòng có thể dừng sớm hơn. Các mốc G trung gian là bội số của số ứng viên/lượt để không làm thay đổi prompt và kích thước lượt sinh; chỉ G lớn nhất được có lượt cuối yêu cầu phần ngân sách còn lại ít hơn 5. Đầu ra dư được ghi nhận nhưng không chấm. Prompt, seed từng lượt và thứ tự sinh/chấm không phụ thuộc các mốc Q/G nhỏ hơn. Chọn cấu hình chung trên validation, công bố cùng checkpoint LLM, prompt, seed và quy tắc dừng. Giữ chung giới hạn token đầu ra mỗi lượt gọi; báo cáo lượt gọi LLM, thời gian, số đầu ra bị loại và chi phí sinh lại. Loại trùng không tiêu tốn query mới; chi phí bộ lọc hiện nằm trong thời gian tìm kiếm tổng. Không điều chỉnh phương pháp theo kết quả test.

**Cache sinh ứng viên.** Bộ sinh giữ phản hồi thô trong RAM cho câu gốc đang xử lý. Chỉ dùng lại khi system/user prompt, seed và các tham số giải mã trùng nhau; model/tokenizer được cố định trong cùng instance. Cache giữ cả đầu ra lỗi hoặc rỗng, parse lại thành dữ liệu mới mỗi lần trả về và được xóa khi chuyển sang câu gốc khác; không lưu cache ra đĩa hoặc dùng chung giữa các phiên notebook. Mỗi cache hit vẫn tiêu tốn vị trí sinh G như một yêu cầu mới và không làm thay đổi cách tính Q. Seed dựa trên thứ tự yêu cầu, gồm cả cache hit. Giữ thứ tự beam 1/3/5; beam chạy trước tạo cache cho các yêu cầu trùng của beam sau. Chi phí thực tế và thời gian có thể phụ thuộc thứ tự/cache đã có; công bố chính sách cache và dùng tổng yêu cầu sinh khi so sánh công sức tìm kiếm giữa các cấu hình.

**Cấu hình chạy lại trên validation.** Dùng Qwen3-14B NF4 4-bit trên `cuda:0`, encoder classifier trên `cuda:1`; SVM dùng CPU. Notebook bật `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` trước khi khởi động tiến trình attack để giảm phân mảnh khi nạp. Dùng lại môi trường `.venv` với dependency chung, khóa bằng `uv.lock`; model dense không cần môi trường Transformers 4 riêng cho expert MoE. Mặc định seed 42, tối đa 2.048 token đầu ra/lượt. Bốn notebook `scripts/attack_validation_{svm,phobert,visobert,xlmr}.ipynb` nạp checkpoint classifier từ Kaggle Dataset và chạy inference. Mỗi classifier lấy ngẫu nhiên 10 câu được dự đoán đúng mỗi nhãn (30 câu/model), lấy mẫu cố định bằng seed 42. Trong từng classifier, cùng tập câu được dùng cho mọi chế độ và beam width; ID giữa các classifier có thể khác nhau do điều kiện dự đoán đúng. Có 360 lượt tìm kiếm/model (30 câu × 4 chế độ × 3 beam width); chạy một notebook tại một thời điểm. Đây là chạy lại trên validation, chưa phải đánh giá test. Ngưỡng cấu trúc C/W, số ứng viên, giới hạn ngân sách và số token đầu ra là lựa chọn triển khai; `max_span_tokens=4` chưa phải ngưỡng đã được xác lập cho tiếng Việt. Cả bốn lượt Q/G=90 đã hoàn tất trên Kaggle, dùng cùng ref nguồn `270ab41`. Kết quả mới và pilot judge 8B được báo cáo riêng ở Mục 6. Sau lượt thử 30B thất bại, cần dọn cache trọng số cũ hoặc mở phiên Kaggle mới trước khi tải model mới.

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

### 6.2. Implementation and Next Experiments

Đã triển khai bốn notebook `scripts/attack_validation_{svm,phobert,visobert,xlmr}.ipynb`, nạp checkpoint baseline, lọc câu validation dự đoán đúng, sinh/lọc ứng viên C/W/S/MIX, beam search và grid dùng chung quỹ đạo query. Cấu hình baseline ở `src/vihsd_attack/classifiers/config.py`, cấu hình attack ở `src/vihsd_attack/attacks/config.py`; nhãn và thư mục artifacts dùng chung ở `src/vihsd_attack/config.py`, prompt ở `src/vihsd_attack/constants.py`. Notebook clone source và chạy qua môi trường Python 3.12 được khóa bằng `uv.lock`.

Pipeline lưu hai CSV đọc độc lập. `artifacts/attacks/<model>/candidates.csv` có 12 cột: `source_id`, `original`, `original_label`, `parent`, `candidate`, `predicted_label`, `mode`, `step_mode`, `beam_width`, `query`, `generation_used`, `status`. Mỗi dòng giữ ứng viên hoặc vị trí đầu ra lỗi/thiếu; có sẵn câu gốc, nhãn chuẩn và nội dung câu cha để đọc trực tiếp. `query` là thứ tự chấm classifier trong từng câu gốc/chế độ/beam; để trống cùng `predicted_label` nếu không chấm. `generation_used` là tổng vị trí sinh đã yêu cầu tại lần gọi sinh ứng viên, kể cả vị trí bị loại, thiếu hoặc lấy từ cache; các ứng viên cùng lần gọi có cùng giá trị. Để dựng pool tại Q/G, chọn đúng câu gốc/chế độ/beam, `status=scored`, `query <= Q` và `generation_used <= G`. Nội dung `parent` liên kết tới câu gốc hoặc ứng viên đã chấm trước đó trong cùng lượt tìm kiếm, phục hồi được chuỗi chỉnh sửa. Giữ các trạng thái `scored`, `format`, `mode`, `duplicate`, `missing`, `invalid_output`, `extra`, `unscored` để rà bộ lọc. JSON array rỗng hợp lệ sinh các vị trí `missing`; phản hồi rỗng, lỗi parse hoặc không phải array được ghi một dòng `invalid_output` giữ raw, các vị trí còn lại `missing`. Phần tử array sai kiểu/rỗng là `format`. Các vị trí bị loại không tiêu tốn query; phần tử dư `extra` không thêm Q/G.

`artifacts/attacks/<model>/results.csv` có 10 cột: `mode`, `beam_width`, `query_budget`, `generation_budget`, `samples`, `flips`, `queries`, `llm_calls`, `cache_hits`, `seconds`. Mỗi dòng tổng hợp các câu gốc đã chạy xong cho một cấu hình mode/beam/Q/G, kể cả thất bại. `flips` là số câu gốc có ít nhất một biến thể làm lật dự đoán, chưa xác nhận hợp lệ; `queries`, `llm_calls`, `cache_hits` là tổng chi phí trên các câu đó. Thời gian là tổng thời gian quỹ đạo đầy đủ, chỉ ghi ở Q/G lớn nhất; không cộng chi phí giữa các dòng ngân sách vì chúng dùng chung quỹ đạo. File được cập nhật sau mỗi lượt tìm kiếm, `samples` phản ánh mẫu số hiện tại. Grid chạy lại có 19.440 dòng/model, không lặp câu gốc và nhãn. Các CSV pilot trước dùng Q/G tối đa 100, có 24.000 dòng/model. Các CSV pilot trước đã được chuyển schema mà không chạy lại model; vị trí sinh phục hồi từ ranh giới 5 vị trí/lần gọi và được đối chiếu với snapshot Q/G cũ. Margin chỉ dùng trong bộ nhớ, có thể chấm lại bằng checkpoint. Không thêm thư mục seed/thời gian; mỗi notebook lưu vào `artifacts/attacks/<model>/`, chạy lại thay hai CSV tại cùng đường dẫn. Gọi `run_pilot()` không có `output_dir` vẫn mặc định ở `artifacts/attacks/`. Các CSV hiện tại ở `artifacts/attacks/` thuộc lượt 14B mới; input annotation hợp nhất nằm ở `artifacts/annotations/judge_inputs.csv`. Chưa có human annotation.

Skill Codex đã tạo đủ ba file gợi ý cho pool 2.356 đường; kết quả đồng thuận trước human audit ở Mục 6.4. Bước tiếp theo là để từng annotator kiểm tra và sửa trực tiếp file riêng, đo lại agreement trước phân xử, rồi cố định cấu hình chung cho C/W/S/MIX trước test. Các phiếu ba judge cũ đã được dọn, không dùng làm phiếu human. Human review đã được lên kế hoạch nhưng chưa thực hiện. Đối chứng sinh độc lập, ba nhánh riêng, transfer và đánh giá nhiều seed vẫn là thí nghiệm dự kiến.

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

Q=55/G=80 giữ nguyên số nguồn bị lật của cả 48 tổ hợp model/mode/beam, nhưng pool giảm còn 2.103 đường. Đây là quan sát hậu nghiệm trên mẫu nhỏ, chưa phải cấu hình chốt cho test; giảm pool có thể bỏ biến thể hợp lệ cần cho tài nguyên.

Có 39.705 vị trí sinh gồm cache: 25.502 scored, 7.800 mode, 6.170 duplicate, 45 invalid_output, 188 missing. Riêng C, 27,4% vị trí trả lại nguyên parent và 49,2% được chấm classifier. Kiểm tra định tính thấy S thêm sự kiện không có trong nguồn, diễn giải sai viết tắt hoặc thêm ngôn ngữ khác; việc qua bộ lọc cấu trúc chưa xác nhận giữ nghĩa/cấp độ.

Nguồn: tám CSV ở `artifacts/attacks/<model>/`. Kết quả kiểm tra annotation được báo cáo tại Mục 6.4.

### 6.4. Codex-assisted annotation

Pipeline ba model local và `scripts/judge.ipynb` đã được gỡ bỏ. Giữ phần chuẩn bị input tại `src/vihsd_attack/annotations.py`: đọc candidate CSV, chỉ xuất biến thể làm lật nhãn và phục hồi toàn bộ path qua `parent`, kể cả tổ tiên chưa gây flip. Mặc định xuất `artifacts/annotations/judge_inputs.csv`. Không cần checkpoint classifier hoặc GPU để chuẩn bị file. Các CSV của bộ ba judge đã được dọn; input đầy đủ được giữ trong thư mục annotation mới.

Skill dự án `.agents/skills/vihsd-annotate/SKILL.md` quy định rubric, ranh giới C/W/S và các ví dụ đối chứng. Input có 5 cột `source_id,original,original_label,candidate,path`; phiếu GPT và phiếu từng annotator giữ 7 cột, thêm `candidate_label,valid`. Ghép bằng `source_id + path`, không tạo ID riêng. Path đánh số bước trên một dòng, phân cách bằng `->`; mũi tên nằm trong bình luận được escape thành `\->`. Các đường khác nhau tới cùng biến thể được chấm riêng. Chỉ phiếu đã có người kiểm tra mới được mô tả là human-reviewed; hiện chưa có phiếu như vậy.

Thư mục `artifacts/annotations/` hiện giữ input và ba file `annotator-a.csv`, `annotator-b.csv`, `annotator-c.csv`, mỗi file đủ **2.356 đường**. Đây là **ba lượt Codex GPT-6.1 Sol chưa qua human audit**, không phải ba người đã gán tay hoặc ba model độc lập. Kiểm tra schema, khóa nguồn–đường, năm cột nguồn, tập giá trị và quy tắc giữ nhãn không phát hiện lỗi; kiểm tra này không xác nhận ngữ nghĩa.

| Phiếu Codex | YES | NO | UNSURE | Tỷ lệ YES |
|---|---:|---:|---:|---:|
| A | 333 | 1.896 | 127 | 14,13% |
| B | 334 | 1.857 | 165 | 14,18% |
| C | 389 | 1.869 | 98 | 16,51% |

**Đồng thuận trước review.** Tính riêng cho nhãn biến thể và tính hợp lệ; UNSURE là một hạng mục, không loại khỏi mẫu số. Dùng Cohen κ theo cặp, Fleiss κ và Krippendorff α nominal cho ba lượt, theo hướng dẫn đo đồng thuận của Artstein và Poesio [28].

| Quyết định | Cohen κ A–B | A–C | B–C | Fleiss κ | α nominal | Đồng thuận cả ba |
|---|---:|---:|---:|---:|---:|---:|
| Nhãn biến thể | 0,822 | 0,770 | 0,798 | 0,796 | 0,796 | 1.881/2.356 (79,84%) |
| Hợp lệ | 0,799 | 0,792 | 0,783 | 0,791 | 0,791 | 2.119/2.356 (89,94%) |

CI percentile 95% của Fleiss κ lần lượt là **[0,652; 0,901]** và **[0,701; 0,864]**, với 2.000 bootstrap theo cụm 62 source ID, seed 42: rút nguồn đồng xác suất và giữ toàn bộ đường của mỗi nguồn được rút. Khoảng tin cậy này phản ánh bất định trên tập nguồn hiện tại, không phải CI của độ chính xác hoặc ASR. Ba lượt cùng model/rubric có thể chia sẻ lỗi.

Có **599 đường bất đồng ở ít nhất một trường** (25,42%), trong đó 237 đường bất đồng về hợp lệ. Cả ba cùng gán nhãn UNSURE trên 241 đường và hợp lệ UNSURE trên 73 đường. Đồng thuận có thể gồm cùng chưa chắc chắn, không tự trở thành nhãn chuẩn. Cả ba cùng NO trên 1.770 đường; vì NO chiếm ưu thế, cần xét thêm tập dương: hợp của các tập YES có 435 đường, nhưng chỉ 276 đường được cả ba cùng YES (63,45% của hợp). Jaccard YES theo cặp nằm trong 0,689–0,793.

**Phân tích tạm, chưa chốt nhãn cuối.** Nếu yêu cầu ít nhất 2/3 phiếu YES cho đúng một đường, giữ 345 đường (14,64%), tương ứng 339 cặp và 34 nguồn trong hợp tất cả điều kiện. Cả ba YES giữ 276 đường từ 28 nguồn. Không tạo file consensus hoặc áp dụng quy tắc này thành phân xử human.

| Classifier, Q=G=90, beam=5 | C | W | S | MIX |
|---|---:|---:|---:|---:|
| SVM | 5/30 | 1/30 | 2/30 | 7/30 |
| PhoBERT | 10/30 | 0/30 | 3/30 | 11/30 |
| ViSoBERT | 6/30 | 1/30 | 3/30 | 10/30 |
| XLM-R | 4/30 | 0/30 | 5/30 | 10/30 |

Mỗi ô là số nguồn có ít nhất một đường gây lỗi đạt quy tắc tạm hai YES, ghép bằng đúng nguồn và toàn bộ path trong điều kiện đó. MIX beam=5 còn ASR theo LLM 23,3%/36,7%/33,3%/33,3%, so với ASR thô 60,0%/50,0%/50,0%/63,3%. Đây không phải ASR human-reviewed; chưa kiểm định ưu thế MIX hoặc xếp hạng robustness giữa các classifier.

Trong pool đã chọn theo flip, đường thuần C giữ 202/360, chiếm 202/345 đường được hai YES. W→W giữ 16/403 (3,97%), S→S giữ 21/417 (5,04%). Các nhóm khác thành phần nguồn; tỷ lệ này không phải chất lượng sinh trên mọi đầu ra. Trường hợp lệ gộp giữ nghĩa, chế độ và nhãn, nên không thể quy mọi NO cho lỗi mode hoặc trôi nghĩa. Những đường bất đồng giúp ưu tiên thảo luận, nhưng chỉ kiểm tra chúng không xác nhận các đường đồng thuận là đúng. Human review có hỗ trợ LLM [29] vẫn là bước dự kiến; cần công bố ảnh hưởng của gợi ý đối với người kiểm tra.


## 7. Evaluation and Planned Analysis

Với mỗi mô hình, $E_f$ là tập ID câu gốc được dự đoán đúng. Mọi điều kiện attack dùng cùng tập này; thất bại hoặc hết ngân sách vẫn nằm trong mẫu số. $A_i$ là candidate pool của câu $i$ trong đúng chế độ/beam/Q/G:

$$
a_i = \mathbf{1}\left[\exists x' \in A_i:\ f(x') \ne y_i \land V_{\mathrm{LLM}}(x_i,x',y_i) = 1\right].
$$

$$
\mathrm{ASR}_{\mathrm{LLM}} = \frac{\sum_{i \in E_f} a_i}{|E_f|}.
$$

$\mathbf{1}[\cdot]$ bằng 1 khi điều kiện đúng và bằng 0 khi sai; $|E_f|$ là số câu gốc đủ điều kiện.

Mỗi ID nguồn đóng góp tối đa một thành công cho mỗi điều kiện. $V_{\mathrm{LLM}}$ phải lấy theo đúng đường chỉnh sửa, không áp dụng một phiếu YES cho mọi đường dẫn tới cùng biến thể. Trong phân tích tạm ở Mục 6.4, nó bằng 1 khi ít nhất hai lượt Codex cùng YES trên đúng đường đó; đây chưa phải quy tắc kiểm định cuối cho test.

Báo cáo **ASR tự động** trước judge và **$\mathrm{ASR}_{\mathrm{LLM}}$** theo phiếu GPT cho đúng phạm vi đã chấm, kèm tỷ lệ đường/biến thể được chấp nhận. $\mathrm{ASR}_{\mathrm{LLM}}$ là kết quả theo nhãn gợi ý LLM, chưa có human xác nhận; không tính ASR toàn pool từ một mẫu kiểm tra nhỏ. Sau khi có phiếu human cuối, tính riêng ASR human-reviewed trên đúng phạm vi được kiểm định. Schema kiểm định gộp không tách được lỗi giữ nghĩa và lỗi cấp độ. Báo cáo riêng tỷ lệ qua bộ lọc cấu trúc trên các vị trí sinh đã yêu cầu; vị trí thiếu hoặc đầu ra lỗi không qua lọc. Tỷ lệ từ chối, trùng lặp và mức đạt trên đầu ra parse được được báo cáo riêng. Chỉ số bổ sung gồm truy vấn classifier, lượt gọi LLM, thời gian, ASR theo nhãn và chuyển đổi `HATE/OFFENSIVE -> CLEAN`.

Tập test đối kháng giữ toàn bộ biến thể thành công hợp lệ theo Mục 4; ASR vẫn tính theo ID câu gốc và từng điều kiện attack, không đếm mỗi biến thể thành một lần attack thành công độc lập. Điểm trên tập hợp nhất được báo cáo theo classifier bị nhắm tới và khả năng chuyển giao; tập này được chọn theo lỗi của các classifier tham gia xây dựng, nên không dùng riêng điểm trên tập hợp nhất để suy luận thứ hạng robustness tổng quát.

Để đo hiệu năng toàn test trước/sau attack cho từng classifier và điều kiện, thay mỗi câu gốc có attack thành công hợp lệ bằng toàn bộ $n_i$ biến thể tương ứng, mỗi biến thể mang trọng số $1/n_i$; nếu không có thì giữ câu gốc với trọng số 1. Các câu sai sẵn ở bản gốc được giữ nguyên. Báo cáo macro-F1 và F1 theo lớp từ ma trận nhầm lẫn có trọng số, để mỗi ID câu gốc có tổng trọng số bằng 1 như ở bản clean. Cách tính điểm này không loại bớt biến thể khỏi dataset phát hành.

Phân tích dự kiến gồm: (1) ASR theo ngân sách và tỷ lệ tuân thủ chế độ cho H1; (2) MIX so với từng cấp độ và đối chứng ba nhánh riêng cho H2; (3) chênh lệch trước/sau LLM judge và bất đồng giữa các judge; H3 về human annotation chưa được thực hiện; (4) ma trận chuyển giao và lỗi LLM ngoài phạm vi hướng dẫn. So sánh giữa mô hình bổ sung kết quả trên tập giao các câu cùng dự đoán đúng, kèm độ bao phủ. Ứng viên sai chế độ không được chuyển sang nhóm khác để tính thành công của điều kiện đã yêu cầu.

Dùng paired bootstrap theo **ID câu gốc** để ước lượng khoảng tin cậy, báo cáo riêng biến thiên giữa seed. Các so sánh chính và ngưỡng chênh lệch thực tiễn được chốt trước test; điều chỉnh kiểm định nhiều so sánh khi cần. Sự thay đổi tách từ và phân mảnh subword được xem là phân tích thăm dò.

## 8. Conclusion

Đã hoàn thành bốn baseline seed 42 và lượt validation Qwen3-14B NF4 4-bit trên 30 câu/model, Q/G tối đa 90, hai vòng và beam 1/3/5. MIX beam=5 đạt ASR tự động 60,0%/50,0%/50,0%/63,3% trên SVM/PhoBERT/ViSoBERT/XLM-R. Pool có 2.356 đường từ 2.307 cặp. Pipeline ba judge đã được gỡ bỏ sau các dấu hiệu lệch nhãn; các output cũ đã được dọn. Hướng hiện tại là GPT-6.1 Sol qua skill Codex và human review; input annotation đầy đủ đã được chuẩn bị. Ba lượt Codex đã chấm đủ pool, đạt Fleiss κ nhãn/hợp lệ 0,796/0,791; quy tắc tạm hai YES giữ 345 đường. Bước tiếp theo là human kiểm tra các file gợi ý, đo lại agreement trước phân xử, rồi cố định cấu hình trước test. Chưa có human annotation, kiểm định ý nghĩa thống kê, transfer hoặc kết quả attack trên test; H1–H3 chưa được xác nhận đầy đủ.

## Limitations

Baseline và lượt attack mới hiện chỉ có một seed; attack dùng 30 câu/model, tổng 108 source ID, không có giao chung cả bốn mẫu. Pool đã có ba lượt Codex toàn tập, chưa có human review. CI của agreement đã tính theo cụm nguồn; chưa kiểm định ưu thế ASR hoặc suy luận độ ổn định qua seed. Bộ lọc W dùng diff trên đơn vị chữ/số, nhạy với căn chỉnh và có thể nhận lỗi ký tự hoặc viết lại quá rộng đối với bình luận ngắn. Bộ lọc S chỉ kiểm tra hình thức, có thể nhận thay từ hoặc lỗi chính tả; đánh giá cấp độ sau đó phụ thuộc LLM judge. Các cấp độ không được giả định tách biệt tuyệt đối; tỷ lệ qua bộ lọc và tỷ lệ được judge chấp nhận phải được báo cáo riêng. Bộ judge cũ chưa được hiệu chuẩn bằng human và đã ngừng sử dụng; đầu ra SEA-LION ở pilot 8B và SeaLLM ở pool 14B có phân bố bất thường. Hướng Codex chưa được đối chiếu với human; ba file hiện tại đo đồng thuận giữa các lượt cùng model, không phải human IAA. CSV không lưu đầy đủ revision, reasoning và lịch sử ngữ cảnh từng phiên. Ba annotator về sau cùng dùng gợi ý GPT có thể chịu ảnh hưởng chung, nên agreement không tự chứng minh độ chính xác. Kết luận bị giới hạn bởi ViHSD, các classifier và checkpoint LLM được chọn. Cùng LLM và beam search vẫn có thể khác nhau về khả năng tuân thủ, chất lượng và chi phí giữa các chế độ; kết quả không tự động khái quát sang LLM khác. Không đo khoảng cách tổng nên không thể kết luận các điều kiện có cùng mức thay đổi văn bản; lợi ích MIX cần được diễn giải cùng với lịch sử chỉnh sửa và kết quả LLM judge; kiểm định bởi con người để sau. Ranh giới giữa thay từ và paraphrase có trường hợp mơ hồ, cần công bố quy tắc phân loại và mức đồng thuận. Annotation có thể bất đồng ở bình luận thiếu ngữ cảnh. Không tìm được adversarial example không chứng minh robustness tuyệt đối; thiết lập chính chỉ xét attacker được xem điểm số.

## Ethics Statement

Khi triển khai human annotation ở phiên bản sau, cần thông báo về nội dung xúc phạm và cơ chế bỏ qua mẫu gây khó chịu. Chia sẻ dữ liệu dẫn xuất tuân theo điều kiện ViHSD; nếu không được phân phối lại văn bản, cung cấp ID, metadata và mã tái dựng cho người có quyền truy cập. Tài nguyên được xây dựng nhằm đánh giá điểm yếu và hỗ trợ cải thiện hệ thống phát hiện nội dung độc hại.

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
