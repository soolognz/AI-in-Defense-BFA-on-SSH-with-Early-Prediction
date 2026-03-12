"""
Tests for the preprocessing pipeline.
"""

import os
import tempfile
import unittest

import numpy as np
import pandas as pd

from src.preprocessing.feature_config import (
    CRITICAL_FEATURES,
    IMPORTANT_FEATURES,
    ZERO_VARIANCE_COLUMNS,
)
from src.preprocessing.pipeline import IDSPreprocessor


class TestIDSPreprocessor(unittest.TestCase):
    """Test the IDSPreprocessor class."""

    def setUp(self):
        self.preprocessor = IDSPreprocessor(task="binary")

    def test_init(self):
        assert self.preprocessor.task == "binary"
        assert self.preprocessor.target_col == "Label"
        assert self.preprocessor.selected_features is None

    def test_encode_labels_binary(self):
        df = pd.DataFrame({
            "Label": ["BENIGN", "SSH-Patator", "BENIGN", "DoS Hulk"],
            "feat1": [1.0, 2.0, 3.0, 4.0],
        })
        result = self.preprocessor.encode_labels(df)
        np.testing.assert_array_equal(result["y"].values, [0, 1, 0, 1])

    def test_encode_labels_ssh(self):
        preprocessor = IDSPreprocessor(task="ssh")
        df = pd.DataFrame({
            "Label": ["BENIGN", "SSH-Patator", "DoS Hulk", "BENIGN"],
            "feat1": [1.0, 2.0, 3.0, 4.0],
        })
        result = preprocessor.encode_labels(df)
        np.testing.assert_array_equal(result["y"].values, [0, 1, 2, 0])

    def test_clean_data_removes_nan(self):
        df = pd.DataFrame({
            "Label": ["BENIGN", "BENIGN", "SSH-Patator"],
            "feat1": [1.0, np.nan, 3.0],
            "feat2": [4.0, 5.0, 6.0],
        })
        result = self.preprocessor.clean_data(df)
        assert len(result) == 2

    def test_clean_data_removes_inf(self):
        df = pd.DataFrame({
            "Label": ["BENIGN", "BENIGN", "SSH-Patator"],
            "feat1": [1.0, np.inf, 3.0],
            "feat2": [4.0, 5.0, 6.0],
        })
        result = self.preprocessor.clean_data(df)
        assert len(result) == 2

    def test_clean_data_removes_duplicates(self):
        df = pd.DataFrame({
            "Label": ["BENIGN", "BENIGN", "SSH-Patator"],
            "feat1": [1.0, 1.0, 3.0],
            "feat2": [2.0, 2.0, 4.0],
        })
        result = self.preprocessor.clean_data(df)
        assert len(result) == 2

    def test_correlation_filter(self):
        np.random.seed(42)
        n = 100
        feat1 = np.random.randn(n)
        feat2 = feat1 + np.random.randn(n) * 0.01  # Highly correlated
        feat3 = np.random.randn(n)  # Independent
        X = np.column_stack([feat1, feat2, feat3])
        self.preprocessor.feature_cols = ["feat1", "feat2", "feat3"]
        keep_idx = self.preprocessor.correlation_filter(X, threshold=0.9)
        assert len(keep_idx) < 3  # At least one should be removed

    def test_filter_ssh_traffic(self):
        df = pd.DataFrame({
            "Destination Port": [22, 80, 22, 443, 22],
            "Label": ["BENIGN", "BENIGN", "SSH-Patator", "BENIGN", "BENIGN"],
        })
        result = IDSPreprocessor.filter_ssh_traffic(df)
        assert len(result) == 3
        assert all(result["Destination Port"] == 22)

    def test_save_and_load_preprocessed(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            X = np.random.randn(100, 10)
            y = np.random.randint(0, 2, 100)
            np.save(os.path.join(tmpdir, "X_train.npy"), X)
            np.save(os.path.join(tmpdir, "y_train.npy"), y)
            np.save(os.path.join(tmpdir, "X_val.npy"), X[:20])
            np.save(os.path.join(tmpdir, "y_val.npy"), y[:20])
            np.save(os.path.join(tmpdir, "X_test.npy"), X[:30])
            np.save(os.path.join(tmpdir, "y_test.npy"), y[:30])

            (X_tr, y_tr), (X_v, y_v), (X_te, y_te) = \
                IDSPreprocessor.load_preprocessed(tmpdir)
            assert X_tr.shape == (100, 10)
            assert len(y_tr) == 100


class TestFeatureConfig(unittest.TestCase):
    """Test feature configuration constants."""

    def test_critical_features_not_empty(self):
        assert len(CRITICAL_FEATURES) >= 7

    def test_no_duplicates_in_feature_lists(self):
        all_features = CRITICAL_FEATURES + IMPORTANT_FEATURES
        assert len(all_features) == len(set(all_features))

    def test_zero_variance_columns_known(self):
        assert "Bwd PSH Flags" in ZERO_VARIANCE_COLUMNS
        assert len(ZERO_VARIANCE_COLUMNS) == 8


if __name__ == "__main__":
    unittest.main()
