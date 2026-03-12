# Application of AI in Detecting and Preventing Brute-Force Attacks on SSH Systems with Early Prediction

## Overview

This project implements an AI-based system that analyzes SSH logs to detect brute-force attacks and predict them early before they reach dangerous levels. Using anomaly detection models (Isolation Forest, LOF, One-Class SVM), the system identifies abnormal login patterns and uses a dynamic threshold mechanism to issue warnings proactively. The solution integrates with Fail2Ban to block malicious IPs and provides visualization via Kibana.

## Architecture

```
SSH Server (/var/log/auth.log)
    │
    ├──> Logstash (collect + parse)
    │        │
    │        └──> Elasticsearch (storage)
    │                    │
    │                    └──> Kibana (dashboards)
    │
    └──> Python AI Pipeline
             │
             ├──> Preprocessing (Pandas, feature engineering)
             ├──> Isolation Forest (core detection model)
             ├──> LOF / One-Class SVM (benchmark comparison)
             ├──> Dynamic Threshold Engine (early prediction)
             ├──> Alert Engine (severity classification)
             └──> Fail2Ban Integration (auto-block)
```

## Project Structure

```
capstone-project/
├── config/          # Logstash, Fail2Ban, Elasticsearch configs
├── src/             # Main source code
│   ├── preprocessing/   # Data pipeline (IDSPreprocessor)
│   ├── models/          # AI models (IF, LOF, OCSVM)
│   ├── detection/       # Dynamic threshold, log parser, alerts
│   ├── prevention/      # Fail2Ban integration
│   └── monitor/         # Real-time monitoring script
├── notebooks/       # Jupyter notebooks for exploration
├── scripts/         # Setup and attack simulation scripts
├── tests/           # Unit and integration tests
├── models/          # Saved model files (.pkl)
├── data/            # Preprocessed datasets (.npy)
├── docs/            # Documentation
└── kibana/          # Dashboard export files
```

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Preprocess Dataset (CIC-IDS-2017)
```bash
python -m src.preprocessing.pipeline --data-dir /path/to/CIC-IDS-2017/ --task binary
```

### 3. Train Models
```bash
python -m src.models.model_compare --data-dir data/ --output-dir models/
```

### 4. Start Real-time Monitor
```bash
sudo python -m src.monitor.ai_monitor --log-path /var/log/auth.log --model models/isolation_forest.pkl
```

## Key Features

- **Early Prediction**: Warns of attacks BEFORE they reach Fail2Ban's static threshold
- **Dynamic Threshold**: EWMA-based adaptive threshold that adjusts to real-time traffic patterns
- **Model Comparison**: Rigorous comparison of Isolation Forest vs LOF vs One-Class SVM
- **End-to-End Integration**: Log collection → AI detection → alert → auto-block → visualization

## Datasets

- **CIC-IDS-2017**: 2,830,743 records, 79 features (standard IDS benchmark)
- **Lab SSH Logs**: Real logs from simulated brute-force attacks (Hydra + custom scripts)

## Hardware Requirements

- 2x PCs with Intel i7 processor, 8 GB RAM, 20 GB disk
- VMware/VirtualBox for virtualized environment

## Technology Stack

| Component | Technology |
|-----------|-----------|
| AI/ML | Python, Scikit-learn, Pandas, NumPy |
| Log Management | ELK Stack (Elasticsearch, Logstash, Kibana) |
| Prevention | Fail2Ban |
| OS | Ubuntu 22.04 LTS |
| Virtualization | VMware / VirtualBox |
