"""
Complete preprocessing pipeline for CIC-IDS-2017/2018 datasets.
Based on methodology from 8+ research papers.

Pipeline order (avoiding data leakage):
  Load -> Clean -> Encode -> Split -> Scale -> Feature Select -> Resample

References:
- Urmi et al. (2024): Z-score, RFE/MI/Lasso, zero-variance removal
- Cetin (2022): GA-based FS, 23 features, Z-score, MLP ensemble
- Hybrid IDS (2024): RUS + SMOTE, CNN+Transformer, 70/10/20 split
"""

import argparse
import glob
import logging
import os
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import kurtosis
from sklearn.feature_selection import VarianceThreshold
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

from .feature_config import (
    LABEL_COLUMN,
    PROBLEMATIC_COLUMNS,
    ZERO_VARIANCE_COLUMNS,
)

warnings.filterwarnings("ignore")
logger = logging.getLogger(__name__)


class IDSPreprocessor:
    """Complete preprocessing pipeline for IDS datasets."""

    def __init__(self, target_col=LABEL_COLUMN, task="binary"):
        """
        Args:
            target_col: Name of the label column.
            task: One of 'binary', 'multi', 'ssh'.
        """
        self.target_col = target_col
        self.task = task
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.selected_features = None
        self.feature_cols = None
        self.dropped_corr_features = None

    # ------------------------------------------------------------------
    # Step 1: Data Loading & Merging
    # ------------------------------------------------------------------
    def load_data(self, data_dir):
        """Load and merge all CSV files from a directory."""
        csv_files = sorted(glob.glob(os.path.join(data_dir, "*.csv")))
        if not csv_files:
            raise FileNotFoundError(f"No CSV files found in {data_dir}")

        logger.info(f"Found {len(csv_files)} CSV files in {data_dir}")
        dfs = []
        for f in csv_files:
            logger.info(f"  Loading {os.path.basename(f)}...")
            df = pd.read_csv(f, encoding="utf-8", low_memory=False)
            df.columns = df.columns.str.strip()
            dfs.append(df)

        merged = pd.concat(dfs, ignore_index=True)
        logger.info(f"Merged: {merged.shape[0]:,} records, {merged.shape[1]} features")
        return merged

    # ------------------------------------------------------------------
    # Step 2: Data Cleaning
    # ------------------------------------------------------------------
    def clean_data(self, df):
        """Remove NaN, Inf, duplicates, zero-variance and problematic columns."""
        initial_rows = len(df)
        initial_cols = df.shape[1]

        label_col = df[self.target_col].copy()
        numeric_cols = df.columns.drop(self.target_col)
        df[numeric_cols] = df[numeric_cols].apply(pd.to_numeric, errors="coerce")
        df[self.target_col] = label_col

        df.replace([np.inf, -np.inf], np.nan, inplace=True)

        nan_count = df.isnull().sum().sum()
        df.dropna(inplace=True)
        logger.info(f"  Removed {nan_count:,} NaN/Inf values")

        dup_before = len(df)
        df.drop_duplicates(inplace=True)
        logger.info(f"  Removed {dup_before - len(df):,} duplicates")

        cols_to_remove = [c for c in PROBLEMATIC_COLUMNS if c in df.columns]
        df.drop(columns=cols_to_remove, inplace=True, errors="ignore")
        if cols_to_remove:
            logger.info(f"  Removed problematic columns: {cols_to_remove}")

        known_zv = [c for c in ZERO_VARIANCE_COLUMNS if c in df.columns]
        df.drop(columns=known_zv, inplace=True, errors="ignore")

        numeric_df = df.select_dtypes(include=[np.number])
        selector = VarianceThreshold(threshold=0)
        selector.fit(numeric_df)
        zv_cols = numeric_df.columns[~selector.get_support()].tolist()
        remaining_zv = [c for c in zv_cols if c not in known_zv]
        if remaining_zv:
            df.drop(columns=remaining_zv, inplace=True)
            logger.info(f"  Removed additional zero-variance columns: {remaining_zv}")

        logger.info(f"  Cleaning: {initial_rows:,} -> {len(df):,} rows, "
                     f"{initial_cols} -> {df.shape[1]} cols")
        return df

    # ------------------------------------------------------------------
    # Step 3: Label Encoding
    # ------------------------------------------------------------------
    def encode_labels(self, df):
        """Encode labels based on task type."""
        if self.task == "binary":
            df["y"] = (df[self.target_col] != "BENIGN").astype(int)
        elif self.task == "ssh":
            df["y"] = df[self.target_col].apply(
                lambda x: 0 if x == "BENIGN" else (1 if x == "SSH-Patator" else 2)
            )
        else:
            df["y"] = self.label_encoder.fit_transform(df[self.target_col])

        class_dist = df["y"].value_counts().sort_index()
        logger.info(f"  Class distribution:\n{class_dist.to_string()}")
        return df

    # ------------------------------------------------------------------
    # Step 4: Feature / Target Separation
    # ------------------------------------------------------------------
    def get_features_and_target(self, df):
        """Separate features and target variable."""
        exclude = [self.target_col, "y"]
        self.feature_cols = [c for c in df.columns if c not in exclude]
        X = df[self.feature_cols].values.astype(np.float64)
        y = df["y"].values
        return X, y

    # ------------------------------------------------------------------
    # Step 5: Correlation Filter
    # ------------------------------------------------------------------
    def correlation_filter(self, X_train, threshold=0.9):
        """Remove features with correlation > threshold."""
        df_corr = pd.DataFrame(X_train, columns=self.feature_cols)
        corr_matrix = df_corr.corr().abs()
        upper = corr_matrix.where(
            np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
        )
        to_drop = [col for col in upper.columns if any(upper[col] > threshold)]
        self.dropped_corr_features = to_drop
        keep_idx = [i for i, c in enumerate(self.feature_cols) if c not in to_drop]
        remaining = [self.feature_cols[i] for i in keep_idx]
        logger.info(f"  Correlation filter: {len(self.feature_cols)} -> "
                     f"{len(remaining)} features (dropped {len(to_drop)})")
        self.selected_features = remaining
        return keep_idx

    # ------------------------------------------------------------------
    # Step 6: Kurtosis-based Feature Ranking (for Anomaly Detection)
    # ------------------------------------------------------------------
    def kurtosis_ranking(self, X_train, feature_names, top_k=20):
        """Rank features by kurtosis for Isolation Forest optimization."""
        kurt_scores = np.array([
            kurtosis(X_train[:, i], fisher=True) for i in range(X_train.shape[1])
        ])
        top_idx = np.argsort(np.abs(kurt_scores))[::-1][:top_k]
        selected = [feature_names[i] for i in top_idx]
        logger.info(f"  Kurtosis ranking: selected top {len(selected)} features")
        return selected, top_idx.tolist(), kurt_scores

    # ------------------------------------------------------------------
    # Full Pipeline
    # ------------------------------------------------------------------
    def run_pipeline(self, data_dir, test_size=0.2, val_size=0.1,
                     corr_threshold=0.9, save_dir=None):
        """
        Execute the full preprocessing pipeline.

        Returns:
            (X_train, y_train), (X_val, y_val), (X_test, y_test)
        """
        logger.info("=" * 60)
        logger.info("STARTING PREPROCESSING PIPELINE")
        logger.info("=" * 60)

        # Step 1: Load
        logger.info("\n[Step 1] Loading data...")
        df = self.load_data(data_dir)

        # Step 2: Clean
        logger.info("\n[Step 2] Cleaning data...")
        df = self.clean_data(df)

        # Step 3: Encode
        logger.info("\n[Step 3] Encoding labels...")
        df = self.encode_labels(df)

        # Step 4: Separate features/target
        logger.info("\n[Step 4] Separating features and target...")
        X, y = self.get_features_and_target(df)
        logger.info(f"  Features: {X.shape[1]}, Samples: {X.shape[0]:,}")

        # Step 5: Split FIRST to prevent data leakage
        logger.info("\n[Step 5] Splitting data (stratified)...")
        X_temp, X_test, y_temp, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        val_ratio = val_size / (1 - test_size)
        X_train, X_val, y_train, y_val = train_test_split(
            X_temp, y_temp, test_size=val_ratio, random_state=42, stratify=y_temp
        )
        logger.info(f"  Train: {len(X_train):,} | Val: {len(X_val):,} | "
                     f"Test: {len(X_test):,}")

        # Step 6: Scale (fit on train only)
        logger.info("\n[Step 6] Scaling features (Z-score)...")
        X_train = self.scaler.fit_transform(X_train)
        X_val = self.scaler.transform(X_val)
        X_test = self.scaler.transform(X_test)

        # Step 7: Correlation filter
        logger.info("\n[Step 7] Feature selection (correlation filter)...")
        keep_idx = self.correlation_filter(X_train, threshold=corr_threshold)
        X_train = X_train[:, keep_idx]
        X_val = X_val[:, keep_idx]
        X_test = X_test[:, keep_idx]

        # Step 8: Resampling is handled externally per model type
        logger.info("\n" + "=" * 60)
        logger.info("PIPELINE COMPLETE!")
        logger.info(f"  Final shapes - Train: {X_train.shape}, "
                     f"Val: {X_val.shape}, Test: {X_test.shape}")
        logger.info(f"  Selected features: {len(self.selected_features)}")
        logger.info("=" * 60)

        if save_dir:
            self._save_artifacts(save_dir, X_train, y_train, X_val, y_val,
                                 X_test, y_test)

        return (X_train, y_train), (X_val, y_val), (X_test, y_test)

    def _save_artifacts(self, save_dir, X_train, y_train, X_val, y_val,
                        X_test, y_test):
        """Save preprocessed data and scaler to disk."""
        os.makedirs(save_dir, exist_ok=True)
        model_dir = os.path.join(os.path.dirname(save_dir), "models")
        os.makedirs(model_dir, exist_ok=True)

        np.save(os.path.join(save_dir, "X_train.npy"), X_train)
        np.save(os.path.join(save_dir, "y_train.npy"), y_train)
        np.save(os.path.join(save_dir, "X_val.npy"), X_val)
        np.save(os.path.join(save_dir, "y_val.npy"), y_val)
        np.save(os.path.join(save_dir, "X_test.npy"), X_test)
        np.save(os.path.join(save_dir, "y_test.npy"), y_test)
        joblib.dump(self.scaler, os.path.join(model_dir, "scaler.pkl"))
        joblib.dump(self.selected_features,
                    os.path.join(model_dir, "selected_features.pkl"))
        logger.info(f"  Saved artifacts to {save_dir} and {model_dir}")

    # ------------------------------------------------------------------
    # Utility: Load preprocessed data
    # ------------------------------------------------------------------
    @staticmethod
    def load_preprocessed(data_dir):
        """Load previously saved preprocessed data."""
        return (
            (np.load(os.path.join(data_dir, "X_train.npy")),
             np.load(os.path.join(data_dir, "y_train.npy"))),
            (np.load(os.path.join(data_dir, "X_val.npy")),
             np.load(os.path.join(data_dir, "y_val.npy"))),
            (np.load(os.path.join(data_dir, "X_test.npy")),
             np.load(os.path.join(data_dir, "y_test.npy"))),
        )

    # ------------------------------------------------------------------
    # SSH-specific filtering
    # ------------------------------------------------------------------
    @staticmethod
    def filter_ssh_traffic(df, port_col="Destination Port"):
        """Filter dataset to SSH traffic only (port 22)."""
        ssh_df = df[df[port_col] == 22].copy()
        logger.info(f"  SSH filter: {len(df):,} -> {len(ssh_df):,} records")
        return ssh_df

    # ------------------------------------------------------------------
    # SMOTE resampling (for supervised models)
    # ------------------------------------------------------------------
    @staticmethod
    def apply_smote(X_train, y_train, k_neighbors=5):
        """Apply SMOTE oversampling to training data only."""
        try:
            from imblearn.over_sampling import SMOTE
        except ImportError:
            logger.warning("imbalanced-learn not installed, skipping SMOTE")
            return X_train, y_train

        smote = SMOTE(k_neighbors=k_neighbors, random_state=42)
        X_res, y_res = smote.fit_resample(X_train, y_train)
        logger.info(f"  SMOTE: {len(X_train):,} -> {len(X_res):,} samples")
        unique, counts = np.unique(y_res, return_counts=True)
        logger.info(f"  Class distribution after SMOTE: "
                     f"{dict(zip(unique.tolist(), counts.tolist()))}")
        return X_res, y_res


def main():
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s")

    parser = argparse.ArgumentParser(description="CIC-IDS Dataset Preprocessor")
    parser.add_argument("--data-dir", required=True,
                        help="Directory containing CIC-IDS CSV files")
    parser.add_argument("--task", choices=["binary", "multi", "ssh"],
                        default="binary", help="Classification task type")
    parser.add_argument("--output-dir", default="data",
                        help="Directory to save preprocessed data")
    parser.add_argument("--corr-threshold", type=float, default=0.9,
                        help="Correlation threshold for feature filtering")
    args = parser.parse_args()

    preprocessor = IDSPreprocessor(task=args.task)
    preprocessor.run_pipeline(
        data_dir=args.data_dir,
        corr_threshold=args.corr_threshold,
        save_dir=args.output_dir,
    )


if __name__ == "__main__":
    main()
