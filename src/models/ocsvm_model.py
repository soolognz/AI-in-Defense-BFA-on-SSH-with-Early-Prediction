"""
One-Class SVM detector — benchmark model.

Based on:
  - Sadaf et al. (2025): kernel='rbf', nu=0.05, gamma='scale'
  - Zahoor et al. (2025): OCSVM 93.32% acc on TON_IoT
Key properties:
  - RBF kernel maps to high-dimensional space, more robust than LOF
  - nu parameter controls upper bound on training error fraction
  - Compute cost increases with feature count, but still more robust
  - Train on BENIGN data only
"""

import logging
import time

import joblib
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.svm import OneClassSVM

logger = logging.getLogger(__name__)


class OCSVMDetector:
    """Wrapper around sklearn OneClassSVM for SSH anomaly detection."""

    def __init__(self, kernel="rbf", nu=0.05, gamma="scale"):
        self.model = OneClassSVM(
            kernel=kernel,
            nu=nu,
            gamma=gamma,
        )
        self.is_fitted = False
        self.train_time = 0
        self.predict_time = 0

    def fit(self, X_train_benign):
        """Train on BENIGN data only."""
        logger.info(f"Training One-Class SVM on {X_train_benign.shape[0]:,} "
                     f"benign samples, {X_train_benign.shape[1]} features...")
        start = time.time()
        self.model.fit(X_train_benign)
        self.train_time = time.time() - start
        self.is_fitted = True
        logger.info(f"  Training complete in {self.train_time:.2f}s")

    def predict(self, X):
        """Predict: returns 0 (benign) or 1 (attack)."""
        start = time.time()
        raw = self.model.predict(X)
        self.predict_time = time.time() - start
        return np.where(raw == -1, 1, 0)

    def score_samples(self, X):
        """Return anomaly scores normalized to [0, 1], higher = more anomalous."""
        raw_scores = self.model.score_samples(X)
        normalized = 1 - (raw_scores - raw_scores.min()) / (
            raw_scores.max() - raw_scores.min() + 1e-10
        )
        return normalized

    def evaluate(self, X_test, y_test):
        """Full evaluation with standard metrics."""
        y_pred = self.predict(X_test)
        scores = self.score_samples(X_test)

        metrics = {
            "model": "One-Class SVM",
            "accuracy": accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall": recall_score(y_test, y_pred, zero_division=0),
            "f1_score": f1_score(y_test, y_pred, zero_division=0),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
            "classification_report": classification_report(
                y_test, y_pred, target_names=["Benign", "Attack"],
                zero_division=0
            ),
            "train_time_s": self.train_time,
            "predict_time_s": self.predict_time,
        }

        try:
            metrics["roc_auc"] = roc_auc_score(y_test, scores)
        except ValueError:
            metrics["roc_auc"] = None

        tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
        metrics["fpr"] = fp / (fp + tn) if (fp + tn) > 0 else 0

        logger.info(f"  OCSVM Results - Acc: {metrics['accuracy']:.4f}, "
                     f"F1: {metrics['f1_score']:.4f}, "
                     f"FPR: {metrics['fpr']:.4f}")
        return metrics

    def save(self, filepath):
        joblib.dump(self.model, filepath)
        logger.info(f"  Model saved to {filepath}")

    @classmethod
    def load(cls, filepath):
        instance = cls()
        instance.model = joblib.load(filepath)
        instance.is_fitted = True
        return instance
