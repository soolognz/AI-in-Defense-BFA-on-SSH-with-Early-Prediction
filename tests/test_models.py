"""
Tests for AI models (Isolation Forest, LOF, One-Class SVM).
"""

import os
import tempfile
import unittest

import numpy as np

from src.models.isolation_forest import IsolationForestDetector
from src.models.lof_model import LOFDetector
from src.models.model_compare import ModelComparison
from src.models.ocsvm_model import OCSVMDetector


def make_test_data(n_benign=500, n_attack=50, n_features=10, seed=42):
    """Generate synthetic test data for anomaly detection."""
    np.random.seed(seed)
    X_benign = np.random.randn(n_benign, n_features)
    X_attack = np.random.randn(n_attack, n_features) + 5
    X = np.vstack([X_benign, X_attack])
    y = np.array([0] * n_benign + [1] * n_attack)
    return X, y


class TestIsolationForestDetector(unittest.TestCase):

    def setUp(self):
        self.X, self.y = make_test_data()
        self.X_benign = self.X[self.y == 0]
        self.detector = IsolationForestDetector(
            n_estimators=50, max_samples=128
        )

    def test_fit(self):
        self.detector.fit(self.X_benign)
        assert self.detector.is_fitted
        assert self.detector.train_time > 0

    def test_predict_shape(self):
        self.detector.fit(self.X_benign)
        preds = self.detector.predict(self.X)
        assert preds.shape == (len(self.X),)
        assert set(np.unique(preds)).issubset({0, 1})

    def test_score_samples_range(self):
        self.detector.fit(self.X_benign)
        scores = self.detector.score_samples(self.X)
        assert scores.shape == (len(self.X),)
        assert scores.min() >= 0
        assert scores.max() <= 1

    def test_evaluate_returns_metrics(self):
        self.detector.fit(self.X_benign)
        metrics = self.detector.evaluate(self.X, self.y)
        assert "accuracy" in metrics
        assert "f1_score" in metrics
        assert "fpr" in metrics
        assert "confusion_matrix" in metrics
        assert 0 <= metrics["accuracy"] <= 1
        assert 0 <= metrics["f1_score"] <= 1

    def test_save_and_load(self):
        self.detector.fit(self.X_benign)
        tmpdir = tempfile.mkdtemp()
        fpath = os.path.join(tmpdir, "test_model.pkl")
        self.detector.save(fpath)
        loaded = IsolationForestDetector.load(fpath)
        assert loaded.is_fitted
        preds_original = self.detector.predict(self.X)
        preds_loaded = loaded.predict(self.X)
        np.testing.assert_array_equal(preds_original, preds_loaded)
        os.unlink(fpath)
        os.rmdir(tmpdir)

    def test_detects_obvious_anomalies(self):
        self.detector.fit(self.X_benign)
        # Obvious anomaly: far from benign distribution
        anomaly = np.ones((1, 10)) * 10
        pred = self.detector.predict(anomaly)
        assert pred[0] == 1


class TestLOFDetector(unittest.TestCase):

    def setUp(self):
        self.X, self.y = make_test_data()
        self.X_benign = self.X[self.y == 0]
        self.detector = LOFDetector(n_neighbors=20)

    def test_fit_and_predict(self):
        self.detector.fit(self.X_benign)
        preds = self.detector.predict(self.X)
        assert preds.shape == (len(self.X),)

    def test_evaluate(self):
        self.detector.fit(self.X_benign)
        metrics = self.detector.evaluate(self.X, self.y)
        assert "f1_score" in metrics


class TestOCSVMDetector(unittest.TestCase):

    def setUp(self):
        self.X, self.y = make_test_data(n_benign=200, n_attack=20)
        self.X_benign = self.X[self.y == 0]
        self.detector = OCSVMDetector(nu=0.1)

    def test_fit_and_predict(self):
        self.detector.fit(self.X_benign)
        preds = self.detector.predict(self.X)
        assert preds.shape == (len(self.X),)

    def test_evaluate(self):
        self.detector.fit(self.X_benign)
        metrics = self.detector.evaluate(self.X, self.y)
        assert "f1_score" in metrics


class TestModelComparison(unittest.TestCase):

    def setUp(self):
        self.X, self.y = make_test_data(n_benign=300, n_attack=30)

    def test_train_and_evaluate_all(self):
        comparison = ModelComparison()
        comparison.train_all(self.X[:250], self.y[:250])
        results = comparison.evaluate_all(self.X[250:], self.y[250:])
        assert len(results) == 3
        assert "Isolation Forest" in results
        assert "LOF" in results
        assert "One-Class SVM" in results

    def test_comparison_table(self):
        comparison = ModelComparison()
        comparison.train_all(self.X[:250], self.y[:250])
        comparison.evaluate_all(self.X[250:], self.y[250:])
        table = comparison.get_comparison_table()
        assert len(table) == 3
        assert "Model" in table.columns
        assert "F1-Score" in table.columns

    def test_feature_importance_experiment(self):
        comparison = ModelComparison()
        results = comparison.feature_importance_experiment(
            self.X[:250], self.y[:250],
            self.X[250:], self.y[250:],
            feature_steps=[2, 5, 10],
        )
        assert "Isolation Forest" in results
        assert len(results["Isolation Forest"]) == 3


if __name__ == "__main__":
    unittest.main()
