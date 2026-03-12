---

name: Capstone SSH AI Roadmap
overview: Lộ trình triển khai đồ án "Ứng dụng AI trong Phát hiện và Phòng chống Tấn công Brute-force trên hệ thống SSH với Dự đoán Sớm" trong 1 tháng (4 tuần), đảm bảo đầy đủ tất cả modules theo capstone.pdf và đạt chất lượng tối đa.
todos:

- id: week1-env
content: "Tuan 1 Ngay 1-2: Thiet lap VM, SSH Server, ELK Stack, Logstash pipeline"
status: completed
- id: week1-data
content: "Tuan 1 Ngay 2-3: Mo phong tan cong (Hydra + Python script), tai CIC-IDS-2017"
status: completed
- id: week1-preprocess
content: "Tuan 1 Ngay 3-5: Xay dung Data Preprocessing Pipeline (8 buoc, class IDSPreprocessor)"
status: completed
- id: week1-models
content: "Tuan 1 Ngay 5-7: Train 3 AI models (IF, LOF, OCSVM), benchmark metrics, F1 vs Features chart"
status: completed
- id: week2-threshold
content: "Tuan 2 Ngay 8-10: Implement Dynamic Threshold Engine + Early Prediction algorithm"
status: completed
- id: week2-fail2ban
content: "Tuan 2 Ngay 10-12: Tich hop Fail2Ban voi AI output, tao ai_monitor.py"
status: completed
- id: week2-e2e-test
content: "Tuan 2 Ngay 12-14: End-to-end testing (4 test cases), do detection time AI vs Fail2Ban"
status: completed
- id: week3-kibana
content: "Tuan 3 Ngay 15-17: Xay dung 3 Kibana dashboards (Monitoring, AI Performance, Early Prediction)"
status: completed
- id: week3-optimize
content: "Tuan 3 Ngay 17-19: Hyperparameter tuning IF + Dynamic Threshold, Cross-validation"
status: completed
- id: week3-fulltest
content: "Tuan 3 Ngay 19-21: System testing toan dien (15-20 test cases), ghi actual results"
status: completed
- id: week4-docs
content: "Tuan 4 Ngay 22-25: Viet 4 tai lieu (System Analysis, Test Plan, Install Manual, User Manual)"
status: completed
- id: week4-report
content: "Tuan 4 Ngay 25-27: Viet bao cao cuoi ky 40-50 trang + slide trinh bay"
status: completed
- id: week4-demo
content: "Tuan 4 Ngay 27-29: Chuan bi demo, dry run 2-3 lan, quay video backup"
status: completed
- id: week4-buffer
content: "Tuan 4 Ngay 29-30: Buffer review code + tai lieu + chuan bi tra loi phan bien"
status: completed
isProject: false

---

# Lộ trình triển khai - Application of AI in Detecting and Preventing Brute -Force Attacks on SSH Systems with Early Pred iction (1 Tháng)

## Tổng quan kiến trúc hệ thống

```mermaid
flowchart TB
    subgraph dataSource [1. Data Sources]
        SSH_Server["Ubuntu SSH Server\n/var/log/auth.log"]
        CIC["CIC-IDS-2017\nDataset"]
        SimAttack["Hydra/Script\nSimulated Attacks"]
    end

    subgraph logModule [2. Log Collection Module]
        Logstash["Logstash\nCollect + Parse"]
        Preprocess["Python Preprocessor\nPandas + Regex"]
    end

    subgraph aiModule [3. AI Detection Module]
        IForest["Isolation Forest\n- Core Model -"]
        LOF["LOF\nBenchmark"]
        OCSVM["One-Class SVM\nBenchmark"]
        DynThreshold["Dynamic Threshold\nEarly Prediction"]
        Compare["Model Comparison\nMetrics Engine"]
    end

    subgraph alertModule [4. Alert and Prevention Module]
        AlertEngine["Alert Engine\nReal-time Warning"]
        Fail2Ban["Fail2Ban Integration\nAuto-block IPs"]
    end

    subgraph vizModule [5. Visualization Module]
        Elastic["Elasticsearch\nData Storage"]
        Kibana["Kibana Dashboard\nAttack Stats + Metrics"]
    end

    SSH_Server --> Logstash
    SimAttack --> SSH_Server
    CIC --> Preprocess
    Logstash --> Preprocess
    Preprocess --> IForest
    Preprocess --> LOF
    Preprocess --> OCSVM
    IForest --> DynThreshold
    IForest --> Compare
    LOF --> Compare
    OCSVM --> Compare
    DynThreshold --> AlertEngine
    AlertEngine --> Fail2Ban
    Compare --> Kibana
    Preprocess --> Elastic
    AlertEngine --> Elastic
    Elastic --> Kibana
```



---

## TUẦN 1 (Ngày 1-7): Infrastructure + Data Pipeline + AI Core

### Ngày 1-2: Thiết lập môi trường và Lab

**Mục tiêu**: Dựng được toàn bộ lab trong VMware/VirtualBox, sẵn sàng thu data.

- **VM1 - SSH Target Server (Ubuntu 22.04)**:
  - Cài đặt OpenSSH Server, cấu hình cho phép password authentication
  - Bật logging chi tiết: `LogLevel VERBOSE` trong `/etc/ssh/sshd_config`
  - Log output tại `/var/log/auth.log`
  - Cài đặt Python 3.10+, pip, virtualenv
  - Cài đặt Fail2Ban (chưa cấu hình, để sẵn)
- **VM2 - ELK + Monitoring Server (Ubuntu 22.04)**:
  - Cài đặt Elasticsearch 8.x (single node)
  - Cài đặt Logstash 8.x với pipeline config cho SSH logs
  - Cài đặt Kibana 8.x
  - Đảm bảo kết nối giữa 2 VM qua bridge/host-only network
- **Logstash Pipeline Config** (file `/etc/logstash/conf.d/ssh-logs.conf`):

```ruby
input {
  file {
    path => "/var/log/auth.log"
    start_position => "beginning"
    sincedb_path => "/dev/null"
  }
}
filter {
  grok {
    match => { "message" => "%{SYSLOGTIMESTAMP:timestamp} %{HOSTNAME:hostname} sshd\[%{NUMBER:pid}\]: %{GREEDYDATA:ssh_message}" }
  }
  if "Failed password" in [ssh_message] {
    grok {
      match => { "ssh_message" => "Failed password for %{WORD:auth_method}?%{USERNAME:username} from %{IP:src_ip} port %{NUMBER:src_port}" }
    }
    mutate { add_field => { "login_status" => "failed" } }
  }
  if "Accepted password" in [ssh_message] {
    mutate { add_field => { "login_status" => "success" } }
  }
  date {
    match => [ "timestamp", "MMM  d HH:mm:ss", "MMM dd HH:mm:ss" ]
  }
}
output {
  elasticsearch {
    hosts => ["http://elk-server:9200"]
    index => "ssh-logs-%{+YYYY.MM.dd}"
  }
}
```

### Ngày 2-3: Mô phỏng tấn công + Thu thập dữ liệu

**Mục tiêu**: Có dữ liệu SSH log thực tế để làm việc

- **Dùng Hydra để mô phỏng brute-force**:

```bash
hydra -l root -P /usr/share/wordlists/rockyou.txt ssh://target-ip -t 4 -w 5 -V
```

- **Dùng Python script để mô phỏng distributed attack** (nhiều IP, nhiều pattern):

```python
import paramiko, time, random

def simulate_bruteforce(target_ip, usernames, passwords, delay_range=(0.1, 2.0)):
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    for user in usernames:
        for pwd in passwords:
            try:
                client.connect(target_ip, username=user, password=pwd, timeout=5)
                client.close()
            except paramiko.AuthenticationException:
                pass
            except Exception:
                pass
            time.sleep(random.uniform(*delay_range))
```

- **Thu thập ít nhất 3 loại pattern**:
  - Fast brute-force (< 1s giữa các lần thử)
  - Slow brute-force (5-30s giữa các lần thử)
  - Distributed brute-force (nhiều IP, mỗi IP thử 3-5 lần)
- **Song song**: Tải dataset CIC-IDS-2017 từ [https://www.unb.ca/cic/datasets/ids-2017.html](https://www.unb.ca/cic/datasets/ids-2017.html)

### Ngày 3-5: Data Preprocessing Pipeline

**Mục tiêu**: Xây dựng pipeline xử lý dữ liệu hoàn chỉnh, tái sử dụng được.

Tham khảo trực tiếp từ [dataset_preprocessing_pipeline.md](Selected/dataset_preprocessing_pipeline.md) đã có sẵn - đây là tài liệu cực kỳ chi tiết đã tổng hợp từ 8+ papers. 

**Pipeline gồm 8 bước**:

1. **Data Loading & Merging** - Merge 8 CSV files của CIC-IDS-2017
2. **Data Cleaning** - Xử lý NaN, Inf, duplicates, zero-variance features
3. **Label Encoding** - Binary (BENIGN=0, Attack=1) và SSH-specific (3 lop)
4. **Data Splitting** - 70/10/20 Stratified Split (TRƯỚC khi scale để tránh data leakage)
5. **Normalization** - Z-score StandardScaler (fit chỉ trên train set)
6. **Feature Selection** - 3-phase hybrid: Correlation Filter -> Kurtosis ranking -> Validation
7. **Class Imbalance** - SMOTE chỉ trên train set (SSH-Patator chỉ chiếm 0.21%)
8. **SSH Filtering** - Filter `Destination Port == 22`

**Tạo class** `IDSPreprocessor` như trong pipeline.md, lưu thành module `preprocessing.py` để tái sử dụng.

**Deliverable Ngày 5**: File `.npy` cho X_train, y_train, X_val, y_val, X_test, y_test + `scaler.pkl`

### Ngày 5-7: Train AI Models + So sánh

**Mục tiêu**: Train 3 models và có kết quả benchmark đầu tiên.

**Quan trọng**: Tất cả anomaly detection models chỉ train trên dữ liệu BENIGN.

- **Isolation Forest (Core Model)**:

```python
from sklearn.ensemble import IsolationForest
if_model = IsolationForest(
    n_estimators=100,
    max_samples=256,
    contamination='auto',
    random_state=42, n_jobs=-1
)
if_model.fit(X_train_benign)  # Only BENIGN data
```

- **LOF (Benchmark)**:

```python
from sklearn.neighbors import LocalOutlierFactor
lof_model = LocalOutlierFactor(
    n_neighbors=80, novelty=True,
    metric='minkowski', p=2,
    contamination='auto'
)
lof_model.fit(X_train_benign)
```

- **One-Class SVM (Benchmark)**:

```python
from sklearn.svm import OneClassSVM
ocsvm_model = OneClassSVM(
    kernel='rbf', nu=0.05, gamma='scale'
)
ocsvm_model.fit(X_train_benign)
```

- **Đánh giá trên test set** với các metrics: Accuracy, Precision, Recall, F1-Score, False Positive Rate, Confusion Matrix, ROC-AUC
- **Thực nghiệm số features**: Bắt đầu với 7 Critical features, tăng dần lên 20, đo F1 mỗi lần -> vẽ biểu đồ F1 vs Số Features -> tìm điểm bão hòa

**Deliverable cuối Tuần 1**: 3 models đã train, bảng so sánh metrics, biểu đồ F1 vs Features

---

## TUẦN 2 (Ngày 8-14): Dynamic Threshold + Early Prediction + Fail2Ban

### Ngày 8-10: Xây dựng Dynamic Threshold Engine

**Mục tiêu**: Implement cơ chế dự đoán sớm - điểm khác biệt cốt lõi của đồ án

**Thiết kế Dynamic Threshold** (Tham khảo paper "Improving Anomaly Detection with Adaptive Dynamic Threshold"):

```mermaid
flowchart LR
    subgraph input [Input Stream]
        LogStream["SSH Log Events\nReal-time"]
    end

    subgraph windowCalc [Sliding Window Analysis]
        SW["Sliding Window\n60s window"]
        Metrics["Per-IP Metrics:\n- fail_count\n- fail_rate\n- time_between_fails\n- unique_users_tried"]
    end

    subgraph thresholdEngine [Threshold Engine]
        IF_Score["IF Anomaly Score\nper time window"]
        EWMA["EWMA Smoothing\nalpha=0.3"]
        DynThresh["Dynamic Threshold\nmean + k*std"]
        Severity["Severity Levels:\nLOW / MEDIUM / HIGH / CRITICAL"]
    end

    subgraph output [Output]
        Alert["Alert Generation"]
        Block["Fail2Ban Block"]
    end

    LogStream --> SW
    SW --> Metrics
    Metrics --> IF_Score
    IF_Score --> EWMA
    EWMA --> DynThresh
    DynThresh --> Severity
    Severity -->|"HIGH/CRITICAL"| Block
    Severity -->|"MEDIUM+"| Alert
```



**Thuật toán Dynamic Threshold**:

```python
class DynamicThresholdEngine:
    def __init__(self, alpha=0.3, k=3.0, window_size=60):
        self.alpha = alpha      # EWMA smoothing factor
        self.k = k              # Sensitivity multiplier
        self.window_size = window_size
        self.ewma_mean = 0
        self.ewma_var = 0
        self.ip_tracker = {}    # {ip: [timestamps]}

    def update_threshold(self, anomaly_score):
        """Cập nhật dynamic threshold bang EWMA."""
        self.ewma_mean = self.alpha * anomaly_score + (1 - self.alpha) * self.ewma_mean
        diff = anomaly_score - self.ewma_mean
        self.ewma_var = self.alpha * (diff ** 2) + (1 - self.alpha) * self.ewma_var
        threshold = self.ewma_mean + self.k * (self.ewma_var ** 0.5)
        return threshold

    def get_severity(self, score, threshold):
        ratio = score / threshold if threshold > 0 else 0
        if ratio >= 2.0: return "CRITICAL"
        if ratio >= 1.5: return "HIGH"
        if ratio >= 1.0: return "MEDIUM"
        if ratio >= 0.7: return "LOW"
        return "NORMAL"

    def analyze_ip(self, ip, timestamp):
        """Theo dõi hành vi IP theo thời gian - phát hiện sớm."""
        if ip not in self.ip_tracker:
            self.ip_tracker[ip] = []
        self.ip_tracker[ip].append(timestamp)
        recent = [t for t in self.ip_tracker[ip]
                  if timestamp - t <= self.window_size]
        self.ip_tracker[ip] = recent
        return {
            'fail_count': len(recent),
            'fail_rate': len(recent) / self.window_size,
            'avg_interval': self._avg_interval(recent)
        }
```

**Điểm then chốt (Novel Contribution)**: Hệ thống cảnh báo TRƯỚC khi số lần thất bại đạt ngưỡng cố định của Fail2Ban. Ví dụ: Fail2Ban mặc định block sau 5 lần fail, nhưng AI phát hiện pattern bất thường sau lần fail thứ 2-3 dựa trên anomaly score và tốc độ thử.

### Ngày 10-12: Tích hợp Fail2Ban

**Mục tiêu**: Kết nối AI output với Fail2Ban để tự động block.

- **Cấu hình Fail2Ban cơ bản** (`/etc/fail2ban/jail.local`):

```ini
[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 5
bantime = 3600
findtime = 600
```

- **Tạo Fail2Ban custom action** để nhận lệnh từ AI:

```python
import subprocess

def ban_ip(ip, duration=3600):
    """Block IP thong qua Fail2Ban."""
    cmd = f"fail2ban-client set sshd banip {ip}"
    subprocess.run(cmd, shell=True, check=True)

def unban_ip(ip):
    cmd = f"fail2ban-client set sshd unbanip {ip}"
    subprocess.run(cmd, shell=True, check=True)
```

- **Tạo script `ai_monitor.py`** chạy liên tục:
  1. Đọc log mới từ auth.log (tail -f hoặc watchdog)
  2. Extract features từ log entry
  3. Chạy IF model predict
  4. Tính anomaly score -> Dynamic Threshold
  5. Nếu vượt ngưỡng -> gọi ban_ip() + gửi alert vào Elasticsearch

### Ngay 12-14: Testing toàn bộ flow

**Mục tiêu**: Chạy end-to-end test, đo thời gian phản hồi.

- **Test Case 1**: Fast brute-force -> AI phát hiện sau ~2-3 lần fail (trước Fail2Ban)
- **Test Case 2**: Slow brute-force -> AI phát hiện dựa trên anomaly score pattern
- **Test Case 3**: Distributed attack -> AI phát hiện dựa trên tổng hợp nhiều IP
- **Test Case 4**: Legitimate user quên mật khẩu -> KHÔNG false positive
- **Đo metrics**: Detection time, False Positive Rate, True Positive Rate
- **So sánh**: Thời gian phát hiện của AI vs Fail2Ban thuần túy

**Deliverable cuối Tuần 2**: Dynamic Threshold Engine, Fail2Ban integration, Test results

---

## Tuần 3 (Ngày 15-21): Kibana Dashboard + Tối ưu hóa + Testing nâng cao

### Ngày 15-17: Xay dung Kibana Dashboard

**Mục tiêu**: Dashboard trực quan, chuyên nghiệp.

**Dashboard 1 - Attack Monitoring (Real-time)**:

- Line chart: SỐ lượt failed login theo thời gian (per minute)
- Pie chart: Top 10 attacking IPs
- Map: Geo-location của attacking IPs (nếu có GeoIP)
- Table: Recent alerts với severity levels
- Gauge: Hệ thống health status

**Dashboard 2 - AI Model Performance**:

- Bar chart: So sánh Accuracy/Precision/Recall/F1 của IF vs LOF vs OCSVM
- Confusion Matrix visualization cho từng model
- Line chart: ROC Curve overlay 3 models
- Table: Chi tiết metrics (Accuracy, Precision, Recall, F1, FPR)
- Bar chart: F1 Score vs Number of Features (biểu đồ bão hòa)

**Dashboard 3 - Early Prediction Analytics**:

- Line chart: Anomaly Score theo thời gian với Dynamic Threshold line
- Bar chart: So sánh thời gian phát hiện: AI Early Prediction vs Fail2Ban
- Histogram: Phân bố severity levels
- Table: Prediction accuracy (True Positives, False Positives)

### Ngày 17-19: Tối ưu và Fine-tuning

- **Hyperparameter tuning** cho Isolation Forest:
  - Grid search: `n_estimators` (50, 100, 200), `max_samples` (128, 256, 512), `contamination` (0.01, 0.05, 0.1, 'auto')
- **Tối ưu Dynamic Threshold**:
  - Thử nghiệm các giá trị `alpha` (0.1, 0.2, 0.3, 0.5) va `k` (2.0, 2.5, 3.0, 3.5)
  - Tìm bộ tham số cho F1 cao nhất trên validation set
- **Cross-validation**: 5-fold StratifiedKFold trên CIC-IDS-2017
- **Xu ly Concept Drift**: Implement cơ chế re-train định kỳ (lưu script, Không cần chạy liên tục cho demo)

### Ngày 19-21: System Testing toàn diện

**Test Plan chính thức** (Cần thiết cho tài liệu):


| Test ID | Test Case                                | Expected Result             | Priority |
| ------- | ---------------------------------------- | --------------------------- | -------- |
| TC01    | Fast brute-force (10 attempts/10s)       | Detect trong < 5s, block IP | HIGH     |
| TC02    | Slow brute-force (1 attempt/30s)         | Detect trong < 3 phut       | HIGH     |
| TC03    | Distributed attack (5 IPs, moi IP 3 lan) | Detect pattern tong hop     | HIGH     |
| TC04    | Normal user fail 1-2 lan                 | KHONG trigger alert         | HIGH     |
| TC05    | AI detect truoc Fail2Ban                 | Thoi gian AI < Fail2Ban     | HIGH     |
| TC06    | Kibana dashboard cap nhat                | Real-time update            | MEDIUM   |
| TC07    | Fail2Ban auto-block sau AI alert         | IP bi block thanh cong      | HIGH     |
| TC08    | System uptime 24h                        | Khong crash, memory stable  | MEDIUM   |


**Deliverable cuối Tuần 3**: Kibana dashboards, Optimized models, Full test results

---

## TUẦN 4 (Ngày 22-30): Tài liệu + Demo + Hoàn thiện

### Ngày 22-25: Viết tài liệu (4 documents bắt buộc)

Theo yêu cầu trong capstone.pdf, cần 4 tài liệu:

**1. System Analysis Document** (~15-20 trang):

- Giới thiệu và phát biểu vấn đề
- Kiến trúc hệ thống tổng quan (sơ đồ như trên)
- Mô tả chi tiết từng module
- Dataset description (CIC-IDS-2017: 2.8M records, 79 features)
- Thiết kế AI models (IF, LOF, OCSVM)
- Thiết kế Dynamic Threshold algorithm
- Thiết kế cơ sở dữ liệu / Elasticsearch schema

**2. Test Plan Document** (~10-15 trang):

- Test strategy và scope
- Test environment description
- Test cases (như bảng trên, mở rộng thành 15-20 test cases)
- Test data description
- Expected vs Actual results
- Bug report template

**3. Installation Manual** (~8-10 trang):

- System requirements (hardware + software)
- Cài đặt Ubuntu Server step-by-step
- Cài đặt ELK Stack step-by-step
- Cài đặt Python environment + dependencies
- Cài đặt và cấu hình Fail2Ban
- Verify installation

**4. User Manual** (~8-10 trang):

- Hướng dẫn khởi động hệ thống
- Hướng dẫn sử dụng Kibana dashboard
- Hướng dẫn xem alerts
- Huong dẫn cấu hình thông số
- Troubleshooting FAQ

### Ngày 25-27: Làm báo cáo cuối kỳ + slide

**Báo cáo cuối kỳ** (~90 trang):

- Chương 1: Gioi thieu (Vấn đề, mục tiêu, phạm vi)
- Chuong 2: Cơ sở lý thuyết (SSH, Brute-force, Isolation Forest, Dynamic Threshold)
- Chuong 3: Thiết kế hệ thống (Kiến trúc, modules, algorithms)
- Chuong 4: Hiện thực (code quan trọng, screenshots)
- Chuong 5: Kết quả thực nghiệm (bảng so sánh, biểu đồ, phân tích)
- Chuong 6: Kết luận và hướng phát triển

**Novel Contribution** (Nhấn mạnh trong báo cáo):

- Hệ thống dùng AI để DỰ ĐOÁN sớm trước khi tấn công đạt mức nguy hiểm
- Dynamic threshold thay vì static threshold của Fail2Ban
- So sánh 3 anomaly detection models trên cùng dataset
- Tích hợp end-to-end: Log -> AI -> Alert -> Block -> Visualize

### Ngày 27-29: Chuẩn bị demo + dry run

- Chạy demo từ đầu đến cuối:
  1. Bật hệ thống
  2. Mở Kibana dashboard
  3. Chạy tấn công từ máy attacker
  4. Xem AI phát hiện trên dashboard
  5. Xem IP bị block bởi Fail2Ban
  6. Show model comparison metrics
- Quay video demo 5-10 phút (backup)
- Thử báo cáo demo 2-3 lần

### Ngày 29-30: Buffer + Review

- Review toàn bộ code, cleanup comments
- Review tài liệu lần, sửa lỗi chính tả
- Đảm bảo tất cả file deliverables đã đầy đủ
- Chuẩn bị câu trả lời cho các câu hỏi phản biện

---

## Cấu Trúc Thư Mục Dự Án

```
capstone-project/
├── README.md
├── requirements.txt
├── config/
│   ├── logstash/ssh-logs.conf
│   ├── fail2ban/jail.local
│   └── elasticsearch/
├── src/
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   ├── pipeline.py          # IDSPreprocessor class
│   │   └── feature_config.py    # Feature lists, constants
│   ├── models/
│   │   ├── __init__.py
│   │   ├── isolation_forest.py  # IF model wrapper
│   │   ├── lof_model.py         # LOF model wrapper
│   │   ├── ocsvm_model.py       # OCSVM model wrapper
│   │   └── model_compare.py     # Comparison + metrics engine
│   ├── detection/
│   │   ├── __init__.py
│   │   ├── dynamic_threshold.py # DynamicThresholdEngine
│   │   ├── log_parser.py        # Real-time log parser
│   │   └── alert_engine.py      # Alert generation
│   ├── prevention/
│   │   ├── __init__.py
│   │   └── fail2ban_integration.py
│   └── monitor/
│       ├── __init__.py
│       └── ai_monitor.py        # Main monitoring script
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_preprocessing.ipynb
│   ├── 03_model_training.ipynb
│   ├── 04_model_comparison.ipynb
│   └── 05_dynamic_threshold.ipynb
├── scripts/
│   ├── simulate_attack.py
│   ├── setup_elk.sh
│   └── setup_fail2ban.sh
├── tests/
│   ├── test_preprocessing.py
│   ├── test_models.py
│   └── test_threshold.py
├── models/             # Saved model files
│   ├── isolation_forest.pkl
│   ├── lof.pkl
│   ├── ocsvm.pkl
│   └── scaler.pkl
├── data/               # Preprocessed data
│   ├── X_train.npy
│   ├── y_train.npy
│   └── ...
├── docs/
│   ├── system_analysis.docx
│   ├── test_plan.docx
│   ├── installation_manual.docx
│   └── user_manual.docx
└── kibana/
    └── dashboard_export.ndjson
```

---

## Những điểm THEN Chốt Để Đạt 10/10

1. **Novel Contribution rõ ràng**: Early Prediction bằng Dynamic Threshold - đây là điểm phân biệt với Fail2Ban truyền thống. Trong báo cáo, luôn nhan manh: "Hệ thống dự đoán TRƯỚC khi tấn công đạt ngưỡng nguy hiểm, giảm thời gian phản hồi từ X giây xuống Y giây"
2. **So sánh AI models nghiêm túc**: Không chỉ đưa ra con số, mà PHÂN TÍCH tại sao IF tốt hơn/kém hơn LOF/OCSVM trong từng trường hợp cụ thể. Trích dẫn papers để chứng minh
3. **End-to-end integration**: Demo được toàn bộ flow từ log -> detect -> alert -> block -> visualize. Đây là điểm thưởng lớn
4. **Tài liệu đầy đủ, chuyên nghiệp**: 4 tài liệu riêng biệt + báo cáo chính. Đúng hình, bảng, sơ đồ
5. **Test plan chi tiết**: Có cả positive tests (phát hiện đúng) và negative tests (không false alarm). Ghi actual results bên cạnh expected
6. **Dataset chuẩn**: Sử dụng CIC-IDS-2017 (được 10+ papers sử dụng), kết hợp với log thực tế từ lab -> tăng tính thuyết phục
7. **Trich dẫn papers**: Có 180 papers sẵn trong thu mục Selected/. Trich dẫn 15-25 papers chính trong báo cáo để thể hiện độ sâu nghiên cứu.

