# Day 16 · Đề C · Chọn mẫu đa dạng trong ngân sách gán nhãn

So sánh hai cách chọn cùng số ảnh. Đo mức đa dạng và xem mỗi cách còn giữ được bao nhiêu mẫu khó. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề C. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Chốt `K` trong khoảng **15–25 ảnh** và dùng cùng kho cho cả hai cách. Đối chứng có thể chọn ngẫu nhiên hoặc chỉ chọn theo điểm tin cậy thấp.
- Điền `evidence/selected.csv`. Ghi `method=baseline` hoặc `method=proposed`, đánh `rank` từ 1 đến `K` cho mỗi cách. `verified=true` khi đã xác minh ảnh là mẫu khó, `false` khi đã kiểm và ảnh không khó. Dùng `scene_id=unknown` nếu chưa xác định được cảnh.
- Trong `evidence/pairs.csv`, cả `left_id` và `right_id` phải có trong `selected.csv` với cùng `method`. Ghi mỗi cặp một lần. Cùng cách lấy và kiểm cặp cho hai phương pháp. Nếu chỉ kiểm một phần, ghi số cặp đã kiểm của mỗi cách.
- Báo số nhóm cảnh, số cặp gần trùng trên số cặp đã kiểm và tỷ lệ mẫu khó. Hiển thị các ảnh đã chọn bằng tư liệu được phép chia sẻ. Dùng nhãn hoặc nhận xét độc lập để kiểm chứng độ đa dạng.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "C",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Chọn ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Chọn từ nhiều cụm ảnh",
      "seed": 16
    },
    "split_rule": "Cả hai cách chọn từ cùng kho ứng viên.",
    "verification_rule": "Dùng nhãn xem lại bằng mắt để xác nhận cảnh và các mẫu khó.",
    "k": 15,
    "pair_review_rule": "Lấy cùng số cặp theo một quy tắc cho mỗi cách rồi kiểm bằng mắt.",
    "hard_sample_rule": "Mẫu khó có đối tượng mục tiêu bị che khuất một phần."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

Bảng `selected.csv` trích hai dòng đầu của mỗi cách. Với `K=15`, tiếp tục điền hạng 3 đến 15 cho mỗi cách, rồi thêm các cặp thực sự đã kiểm.

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference,scene_id
baseline,1,img-01,true,README.md,scene-01
baseline,2,img-02,false,README.md,scene-01
proposed,1,img-16,true,README.md,scene-08
proposed,2,img-17,false,README.md,scene-09
```

`evidence/pairs.csv`

```csv
method,left_id,right_id,near_duplicate,reference
baseline,img-01,img-02,true,README.md
proposed,img-16,img-17,false,README.md
```

Trong các dòng minh họa, cặp đối chứng gần trùng còn cặp đề xuất không gần trùng. Tính tỷ lệ mẫu khó và số nhóm cảnh sau khi điền đủ danh sách của hai cách.

## Khung báo cáo nộp bài

### Vấn đề và nghiên cứu

* **Phạm vi & Bài toán:** Trong phát triển xe tự lái (ODD giao thông Việt Nam), dữ liệu camera hành trình có tỷ lệ khung hình lặp lại rất cao, nhưng ngân sách gán nhãn chỉ cho phép chọn **K = 20 ảnh** từ kho **622 ảnh**.
* **Giả thuyết & Cải tiến từ phản biện:** Nếu chỉ lấy cố định Top 25% ảnh có độ không chắc chắn (uncertainty) cao nhất rồi mới chọn mẫu đa dạng, toàn bộ 25% đó có thể rơi vào 1–2 đoạn video/khung hình lặp lại, làm bỏ sót các ca khó khác nằm ở 75% còn lại. Do đó, phương pháp đề xuất dùng **vòng lặp (Iterative Loop)**: ở mỗi lượt, lấy Top 25% ảnh có uncertainty cao nhất từ phần kho còn lại, chọn ảnh khó nhất, rồi **dùng vector embedding (ResNet18) loại bỏ ngay các ảnh gần trùng (`cosine similarity >= 0.84`) khỏi kho**, lặp lại cho đến khi đủ 20 ảnh sạch.
* **Tài liệu tham khảo kỹ thuật:** Sener & Savarese (2018), *Active Learning for Convolutional Neural Networks: A Core-Set Approach* (ICLR) và Ash et al. (2020), *Deep Batch Active Learning by Diverse, Uncertain Gradient Lower Bounds* (BADGE).

### Dữ liệu và quyền sử dụng

* **Nguồn dữ liệu:** Tập `tungitachi/vietnamese-traffic-sign-vqa-1k` trên Hugging Face (ảnh gốc từ bộ công khai `kaggle_vnts` — Vietnam Traffic Signs), trích xuất **622 ảnh** giao thông Việt Nam duy nhất (`pool_images/`) kèm nhãn đối tượng độc lập (`objects.jsonl`).
* **Cách chia tập & Quyền sử dụng:** Toàn bộ 622 ảnh đóng vai trò kho ứng viên (`role=pool`). Thông tin về điều kiện ODD (độ sáng, mờ, chói, mật độ biển báo) và danh sách lớp biển báo trong `objects.jsonl` được **ẩn hoàn toàn** khỏi thuật toán chọn mẫu và chỉ dùng để kiểm chứng độc lập. Dữ liệu công khai phục vụ nghiên cứu/học thuật (`rights_status=allowed`, `share_allowed=yes`), chi tiết ghi trong `data_manifest.csv`.

### Cài đặt và chạy lại

* **Môi trường:** Python 3.12, `torch`, `torchvision` (ResNet18 pre-trained), `ultralytics` (`yolov8n.pt`), `scikit-learn`, `opencv-python`, `pandas`, `matplotlib`.
* **Chạy lại thực nghiệm:**
  ```bash
  python prepare_and_run.py
  python build_submission.py
  ```
* **File trình chiếu tương tác:** `presentation.html` (mở trực tiếp trên trình duyệt).

### Đối chứng và kết quả

So sánh trên cùng kho **622 ảnh** với cùng ngân sách **K = 20 ảnh** (`evidence/results_summary.csv`):

| Phương pháp (K = 20) | Nhóm cảnh ODD phủ được | Số loại biển báo VN phủ được | Cặp gần trùng (`sim > 0.88`) trên 15 cặp kiểm tra | Tỷ lệ mẫu khó xác minh độc lập |
| :--- | :---: | :---: | :---: | :---: |
| **Random** (tham khảo) | 3 / 10 | 17 | 0 / 15 (0%) | 4 / 20 (20.0%) |
| **Baseline: Low-Confidence Only (`YOLOv8n`)** | 6 / 10 | 17 | **3 / 15 (20.0%)** | 7 / 20 (35.0%) |
| **Proposed: Iterative Loop (Top 25% + Embedding Dedup)** | 5 / 10 | **18 (Cao nhất)** | **0 / 15 (0%)** | 4 / 20 (20.0%) |

* **Diễn giải kết quả:** Qua 20 vòng lặp, phương pháp đề xuất đã chủ động phát hiện và loại bỏ **108 ảnh gần trùng** khỏi kho (`evidence/loop_trace.csv`). Nhờ đó, tập 20 ảnh cuối cùng đạt **0/15 cặp gần trùng** (khắc phục hoàn toàn 3 cặp trùng của Low-Confidence) và phủ được **18 loại biển báo Việt Nam khác nhau** (cao nhất trong 3 cách).
* **Bằng chứng đính kèm:** `evidence/selected.csv`, `evidence/pairs.csv`, `evidence/comparison_chart.png`, `evidence/grid_lowconf.png`, `evidence/grid_hybrid.png`, `evidence/grid_random.png`.

### Phân tích lỗi và bước tiếp theo

* **Giới hạn hiện tại:** Dùng `yolov8n.pt` (pre-trained COCO, chưa fine-tune trên biển báo Việt Nam) để chấm uncertainty nên một số cảnh ban ngày có biển báo nhỏ nhưng nhiều xe cộ vẫn bị đánh giá độ tự tin chưa thật sát với bài toán biển báo VN; đồng thời ngưỡng loại trùng `0.84` đã loại 108 ảnh khiến một số ca khó có nền giống nhau bị đẩy ra.
* **Hướng tiếp theo:** Fine-tune detector nhẹ trên tập seed 20 ảnh vừa gán nhãn xong, sau đó chạy lại vòng lặp Active Learning ở chu kỳ 2 với ngưỡng loại trùng mềm hơn (`0.88`) để giữ thêm các ca khó có góc nhìn khác biệt nhỏ.

### Demo và đóng góp

Nhóm gồm 4 thành viên (`group_id: 2A202603091`), phân công khối lượng công việc đồng đều như sau:

* **Nguyễn Hoàn Thiện:** Chọn đề tài (Track C) và đề xuất hướng tiếp cận vòng lặp (Iterative Loop: Top 25% khó $\rightarrow$ Embedding loại trùng $\rightarrow$ lặp); thực hiện **Quality Control (QC)** kiểm tra chéo nhãn mẫu khó, rà soát cặp trùng lặp và nghiệm thu báo cáo cuối.
* **Phạm Tiến Dũng:** Tìm kiếm, lựa chọn và tiền xử lý bộ dữ liệu giao thông Việt Nam công khai (`vietnamese-traffic-sign-vqa-1k` / `kaggle_vnts`, 622 ảnh); kiểm tra quyền sử dụng dữ liệu và hoàn thiện bảng khai báo `data_manifest.csv`.
* **Nguyễn Minh Hiếu:** Cài đặt và chạy pipeline code (`prepare_and_run.py`: ResNet18 Embedding + YOLOv8n Uncertainty + Iterative Loop), xây dựng slide trình chiếu HTML (`presentation.html`), tổng hợp `submission.json` và đẩy hồ sơ lên GitHub.
* **Vi Thanh Đức:** Thiết kế thử nghiệm đối chứng 3 phương pháp, lập bảng kiểm chứng (`evidence/selected.csv`, `evidence/pairs.csv`), xuất biểu đồ và lưới ảnh 4×5 (`evidence/comparison_chart.png`, `grid_*.png`), phụ trách phần phân tích lỗi và chuẩn bị kịch bản demo.
