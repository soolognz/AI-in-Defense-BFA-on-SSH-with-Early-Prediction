"""
Feature configuration for SSH Brute-Force Detection.
Categorized by importance based on 10+ research papers.

References:
- Hancock et al. (2021): Bwd Packets/s + min_seg_size_forward = AUC 0.997
- Cetin (2022): GA-based feature selection, 23 features optimal
- Urmi et al. (2024): RFECV selected 31-39 features
- Liu et al. (2008): Kurtosis-based subspace for Isolation Forest
"""

CRITICAL_FEATURES = [
    "Destination Port",
    "Bwd Packets/s",
    "min_seg_size_forward",
    "Flow IAT Mean",
    "Flow IAT Max",
    "Flow Duration",
    "Flow Packets/s",
]

IMPORTANT_FEATURES = [
    "Total Fwd Packets",
    "Total Backward Packets",
    "Fwd Packet Length Mean",
    "Fwd Packet Length Std",
    "Fwd Packet Length Max",
    "Bwd Packet Length Max",
    "Bwd Packet Length Mean",
    "Flow IAT Std",
    "Flow IAT Min",
    "Fwd IAT Mean",
    "Fwd IAT Std",
    "Fwd IAT Max",
    "Bwd IAT Mean",
]

USEFUL_FEATURES = [
    "Init_Win_bytes_forward",
    "Init_Win_bytes_backward",
    "SYN Flag Count",
    "ACK Flag Count",
    "PSH Flag Count",
    "Subflow Fwd Packets",
    "Subflow Fwd Bytes",
    "Subflow Bwd Packets",
    "Subflow Bwd Bytes",
    "Average Packet Size",
    "act_data_pkt_fwd",
    "Max Packet Length",
    "Packet Length Mean",
    "Packet Length Std",
    "Packet Length Variance",
]

SUPPORTING_FEATURES = [
    "Fwd Header Length",
    "Bwd Header Length",
    "Fwd IAT Min",
    "Bwd IAT Max",
    "Bwd IAT Min",
    "Bwd IAT Std",
    "FIN Flag Count",
    "URG Flag Count",
    "Down/Up Ratio",
]

ANOMALY_DETECTION_PRIORITY_FEATURES = (
    CRITICAL_FEATURES + IMPORTANT_FEATURES[:6]
)

ZERO_VARIANCE_COLUMNS = [
    "Bwd PSH Flags",
    "Bwd URG Flags",
    "Fwd Avg Bytes/Bulk",
    "Fwd Avg Packets/Bulk",
    "Fwd Avg Bulk Rate",
    "Bwd Avg Bulk Rate",
    "Bwd Avg Bytes/Bulk",
    "Bwd Avg Packets/Bulk",
]

PROBLEMATIC_COLUMNS = [
    "Flow Bytes/s",
    "Flow Packets/s",
]

LABEL_COLUMN = "Label"

LABEL_MAPPING_BINARY = {
    "BENIGN": 0,
}

LABEL_MAPPING_SSH = {
    "BENIGN": 0,
    "SSH-Patator": 1,
}

RECOMMENDED_FEATURES_BY_MODEL = {
    "isolation_forest": {
        "count": "15-20",
        "method": "Kurtosis ranking + Correlation filter",
        "features": CRITICAL_FEATURES + IMPORTANT_FEATURES[:8],
    },
    "lof": {
        "count": "10-15",
        "method": "PCA (85% variance) or MI",
        "features": CRITICAL_FEATURES + IMPORTANT_FEATURES[:5],
    },
    "ocsvm": {
        "count": "15-25",
        "method": "RF importance + Correlation filter",
        "features": CRITICAL_FEATURES + IMPORTANT_FEATURES + USEFUL_FEATURES[:5],
    },
}
