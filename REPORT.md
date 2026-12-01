# Báo cáo Lab Day 17 — Agent Knowledge Base

**Họ tên** Nguyễn Sơn Tùng · **MSSV** 2A202603658 · **Mô hình** Gemma 4 E4B IT Q8_0 qua llama.cpp cho cả hai tầng.

## 0. Đọc repo

- Sáu hệ thống dùng cùng 25 câu hỏi và cùng mô hình sinh câu trả lời. Các hệ thống có truy hồi dùng chung hàm `generate()`, còn closed book dùng prompt riêng vì không có ngữ cảnh. Judge dùng chung prompt và mô hình cho mọi hệ thống. `llm.imap()` cộng bộ đếm token của từng worker vào bộ đếm của luồng gọi. Benchmark chụp bộ đếm của hệ thống trước khi chấm.
- Mỗi trang có `url`, `title`, `section`, `prev`, `next`, `links`, `symbols`, cùng `slug` và nội dung Markdown. Agent có thể xem liên kết và trang kế tiếp. Graph lưu trang kế tiếp thành `NEXT`, liên kết thành `LINKS_TO` và symbol thành `MENTIONS`.
- Có 13 câu single-hop, 4 multi-hop, 3 cross-component, 2 aggregation, 2 unanswerable và 1 conflict. Dự đoán trước khi xem điểm là flat dễ hụt ở câu cần ghép nhiều trang hoặc phát hiện mâu thuẫn.

## 1. Khám phá corpus

| Section | Số trang |
|---|---:|
| about | 5 |
| basics | 8 |
| best-practices | 7 |
| examples | 13 |
| features | 12 |
| graph-nexus | 3 |
| installing | 10 |
| integrations | 6 |
| site | 1 |
| timeline-js | 24 |
| timeline-react | 21 |

Đo theo số ký tự trong phần Markdown. Trang ngắn nhất là `examples-teammessages` (105), dài nhất là `graph-nexus-timeline-js-api` (41.246). Có 16 trang được gắn cờ gần trùng theo Jaccard shingle 5 từ với ngưỡng 0,5 và chỉ so giữa các section. Các symbol xuất hiện trên nhiều trang nhất là `Chart.load` (12), `Chart.layout` (10) và `Chart.foreground` (8).

Các biến thể Timeline JS và React có nội dung giống nhau, nên top-k có thể dành nhiều chỗ cho các đoạn gần trùng. Cùng một tính năng cũng có thể xuất hiện trong trang hướng dẫn, API và tài liệu bảo mật. Câu q11 cần bằng chứng từ cả ba nguồn để đối chiếu yêu cầu thư viện khi xuất PDF.

## 2. Chunking, BM25 và flat RAG

| Câu | Fixed top-6 | Heading top-6 |
|---|---:|---:|
| q01 · WebGL | 1/1 | 1/1 |
| q04 · Combos và layout | 2/2 | 2/2 |
| q09 · Map mode và combos | 1/2 | 1/2 |
| q10 · 3D và map mode | 1/2 | 1/2 |
| q11 · Phụ thuộc PDF | 2/3 | 3/3 |
| q14 · Timeline migration | 2/2 | 2/2 |
| q18 · Deprecation và upgrading | 1/2 | 1/2 |

Trên cả 23 câu có gold, heading lấy đủ nguồn ở 20 câu và fixed ở 19 câu. Breadcrumb đưa tên tính năng vào cả những đoạn chỉ ghi tuỳ chọn hoặc hành vi. Tách camelCase và tên có dấu chấm giúp BM25 khớp cụm “WebGL support” với `GraphNexus.webGLSupport()`. Cả hai chiến lược vẫn bỏ lỡ nguồn thứ hai ở q09, q10 và q18.

## 3. Agentic loop

| Câu | Số bước | Chuỗi hành động | Điều kiện dừng |
|---|---:|---|---|
| q01 | 1 | `answer` | Judge đánh giá đủ bằng chứng từ lần tìm đầu tiên. |
| q13 | 2 | `search` → `answer` | Truy vấn về closed groups trong Timeline 2.0 thêm hai chunk, rồi judge đánh giá đủ. |
| q24 | 3 | `search` → `search` → `search` | Lần cuối không thêm chunk. Câu trả lời từ chối vì tài liệu không nêu giá. |

Trong 25 câu benchmark, judge chọn `search` khi cần thêm bằng chứng và không chọn `follow_links`. Agentic dùng trung bình 2,24 lời gọi và 1.974 token vào / 102 token ra mỗi câu. Flat dùng 1 lời gọi và 1.063 token vào / 74 token ra, tức agentic thêm khoảng 1,24 lời gọi, 911 token vào và 29 token ra mỗi câu.

## 4. Compiled wiki

Wiki giữ cả hai mô tả ở hai trang chủ đề. `export.md` dẫn `features-pdf-export` và nói bộ ghi PDF tích hợp sẵn. `dependencies-security.md` dẫn `about-security` và `integrations-third-party-libraries` và nói cần PDFKit, tuỳ chọn SVG-to-PDFKit. Đối chiếu ba trang gốc xác nhận sự khác biệt.

> CONFLICT: Nexus has no third-party dependencies in the core library [graph-nexus-about-security] vs Nexus includes extra dependencies for map mode and PDF export [graph-nexus-installing-using-graph-nexus-with-plain-javascript].

Dòng lint trên so sánh thư viện lõi với tính năng tuỳ chọn. Hai trang gốc đều cho phép tính năng tuỳ chọn có phụ thuộc. Mâu thuẫn PDF thực sự nằm giữa hai mô tả ở trên. Wiki biên dịch 22 chủ đề từ 110 trang với 132 lời gọi LLM, 210.260 token vào và 48.271 token ra.

## 5. Knowledge graph

Graph đầy đủ có 1.019 node và 3.882 cạnh. Node từ metadata gồm 110 Page, 11 Section, 266 Symbol và 11 Object. Lớp LLM bổ sung 127 Feature, 122 Option, 122 Value, 92 Component, 85 Method, 33 Library, 23 Event và 17 Mode.

| Lớp | Số cạnh | Quan hệ |
|---|---:|---|
| Deterministic | 1.242 | MENTIONS 434, LINKS_TO 347, MEMBER_OF 256, IN_SECTION 110, NEXT 95 |
| LLM | 806 | REQUIRES 336, CONFIGURED_BY 173, PART_OF 147, DEFAULT_IS 48, IGNORES 45, ALTERNATIVE_TO 41, INCOMPATIBLE_WITH 8, REPLACED_BY 8 |
| Derived | 1.834 | MENTIONED_IN 1.108, RELATED 726 |

Trong 820 triple ứng viên, 12 có quan hệ ngoài ontology (1,46%). Sau bước kiểm tra quan hệ, không có ứng viên nào trượt kiểm tra evidence. Bộ lọc giữ 806 triple và chuẩn hoá các kiểu thực thể ngoài ontology thành `Feature`. Chỉ mục graph dùng 110 lời gọi LLM, 148.256 token vào và 67.166 token ra.

- `Map mode → REQUIRES → Leaflet.js` (`basics-map-mode`) chỉ ra phụ thuộc cần nạp trước khi bật bản đồ.
- `PDF chart export → REQUIRES → PDFKit` (`about-security`) lưu một phía của mâu thuẫn q11.
- `PDF Export → REQUIRES → chart.export` (`features-pdf-export`) chỉ ra API để xuất PDF.
- Triple sai `PDF export → REQUIRES → SVG-to-PDFKit` qua bộ lọc vì trích dẫn có thật, nhưng từ “can also use” chỉ mô tả tuỳ chọn. Bộ lọc kiểm sự xuất hiện của evidence và quan hệ hợp lệ, nên vẫn giữ diễn giải sai này.

## 6. GraphRAG

Với q11, cả flat top-6 lẫn GraphRAG đưa được ba trang gold vào ngữ cảnh (PDF Export, Security và Third Party Libraries). Graph đầy đủ khởi đầu từ ba trang BM25 (Third Party Libraries, Security, Architecture) và bốn thực thể (`pdf export`, `library`, `export`, `nexus`). Bỏ hub cut-off tăng subgraph hai hop từ 222 node và 486 cạnh lên 424 node và 1.140 cạnh. Cả ba nguồn gold vẫn xuất hiện và điểm judge vẫn là 0,5 vì GraphRAG tiếp tục chọn phía PDFKit. Với graph chỉ dùng metadata, kích thước tăng từ 22 node và 35 cạnh lên 122 node và 181 cạnh.

## 7. Benchmark

| Hệ thống | Accuracy | Gold-page recall | Giây/câu | Lời gọi | Token vào / ra | USD/câu | Lỗi |
|---|---:|---:|---:|---:|---:|---:|---:|
| closed_book | 46% | 0% | 1,70 | 1,0 | 53 / 86 | 0 | 0 |
| flat | 96% | 93% | 1,93 | 1,0 | 1.063 / 74 | 0 | 0 |
| agentic | 94% | 92% | 2,86 | 2,2 | 1.974 / 102 | 0 | 0 |
| wiki | 76% | 89% | 2,07 | 1,0 | 1.717 / 54 | 0 | 0 |
| graph | 90% | 89% | 2,95 | 1,0 | 2.887 / 56 | 0 | 0 |
| hybrid | 88% | 100% | 1,94 | 1,0 | 2.993 / 71 | 0 | 0 |

1. Flat và graph đồng dẫn single-hop (100%). Flat và agentic đồng dẫn multi-hop (100%) vì có thể ghép đúng chi tiết ở các câu như q23, nơi flat giải thích vì sao layout nhanh hơn và nêu bố cục `lens` mặc định. Flat, agentic và hybrid đồng dẫn cross-component (100%). Wiki đứng đầu conflict (100%) nhờ nêu cả hai mô tả ở q11. Nhóm aggregation có năm hệ thống đồng dẫn (75%) và wiki đạt 50%. Với unanswerable, cả năm hệ thống truy hồi đạt 100% nhờ từ chối ở q24 và q25.
2. Thêm nguồn làm tăng độ phủ nhưng generator vẫn có thể bỏ qua bằng chứng. Hybrid có recall 100% và chỉ đạt accuracy 88%. Ở q11, flat, graph và hybrid có đủ ba nguồn nhưng chỉ nêu phía PDFKit, nên nhận 0,5. Ở q23, hybrid có recall 100% nhưng nêu giảm dữ liệu hiển thị thay cho cơ chế layout chỉ xét các mục cấp cao nhất.
3. Điểm hoà vốn theo token là số token lập chỉ mục chia cho số token tiết kiệm mỗi câu so với flat. Flat dùng trung bình 1.137 token/câu, wiki dùng 1.771 và graph dùng 2.944. Wiki và graph đều dùng nhiều token hơn mỗi câu và thêm lần lượt 258.531 và 215.422 token lập chỉ mục, nên không có điểm hoà vốn theo token. Giá cấu hình cho model local bằng 0 và bỏ qua điện, phần cứng và thời gian vận hành.
4. Kiểm tra tay đồng ý với judge 4/5 (flat q01, agentic q10, wiki q11, agentic q24). Flat q18 đáng 0,5 vì thiếu nhịp phát hành major khoảng một lần mỗi năm, trong khi judge cho 1. Cùng một model sinh và chấm có thể ưu tiên cách diễn đạt quen thuộc hoặc bỏ sót chi tiết trong một câu trả lời nghe hợp lý.
5. Bootstrap ghép cặp 1.000 lần, mỗi lần lấy lại 25 câu có hoàn lại, cho khoảng 95% của chênh lệch với flat là agentic [−6, 0], wiki [−30, −8], graph [−12, 0] và hybrid [−16, −2] điểm phần trăm. Khoảng của agentic và graph chạm 0. Mẫu chỉ có 25 câu, nhóm conflict chỉ có một câu, và benchmark dùng một lần chạy với cùng model cho generator và judge.

## 8. Khuyến nghị

Với bộ tài liệu SDK của công ty, tôi sẽ bắt đầu từ flat RAG vì đạt 96% accuracy, dùng khoảng 1.137 token mỗi câu và có độ trễ trung bình 1,93 giây trên lần chạy này. Tôi sẽ thử truy hồi wiki cho nhóm câu cần đối chiếu tài liệu vì wiki là hệ thống duy nhất nêu được cả hai phía ở q11. Trước khi triển khai, tôi sẽ bổ sung câu hỏi mâu thuẫn và kiểm tra thủ công các câu có recall cao nhưng câu trả lời thiếu một nguồn quan trọng.
