"""
Model Comparison Engine.
Trains all three anomaly detection models and produces a comprehensive comparison
with metrics, charts, and exportable results for Kibana visualization.
"""

import argparse
import json
import logging
import os
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold

from .isolation_forest import IsolationForestDetector
from .lof_model import LOFDetector
from .ocsvm_model import OCSVMDetector

logger = logging.getLogger(__name__)


class ModelComparison:
    """Compare Isolation Forest, LOF, and One-Class SVM on the same dataset."""

    def __init__(self):
        self.models = {
            "Isolation Forest": IsolationForestDetector(),
            "LOF": LOFDetector(),
            "One-Class SVM": OCSVMDetector(),
        }
        self.results = {}
        self.roc_data = {}

    def train_all(self, X_train, y_train):
        """Train all models on BENIGN data only."""
        benign_mask = y_train == 0
        X_benign = X_train[benign_mask]
        logger.info(f"Training all models on {X_benign.shape[0]:,} benign samples...")

        for name, model in self.models.items():
            logger.info(f"\n--- Training {name} ---")
            model.fit(X_benign)

    def evaluate_all(self, X_test, y_test):
        """Evaluate all models and collect comparison metrics."""
        logger.info(f"\nEvaluating all models on {X_test.shape[0]:,} test samples...")

        for name, model in self.models.items():
            logger.info(f"\n--- Evaluating {name} ---")
            metrics = model.evaluate(X_test, y_test)
            self.results[name] = metrics

            scores = model.score_samples(X_test)
            try:
                fpr, tpr, thresholds = roc_curve(y_test, scores)
                self.roc_data[name] = {
                    "fpr": fpr.tolist(),
                    "tpr": tpr.tolist(),
                }
            except ValueError:
                pass

        return self.results

    def cross_validate(self, X, y, n_splits=5):
        """Run stratified k-fold cross-validation for all models."""
        logger.info(f"\nRunning {n_splits}-fold cross-validation...")
        skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)
        cv_results = {name: [] for name in self.models}

        for fold_idx, (train_idx, test_idx) in enumerate(skf.split(X, y)):
            logger.info(f"  Fold {fold_idx + 1}/{n_splits}...")
            X_train_fold, X_test_fold = X[train_idx], X[test_idx]
            y_train_fold, y_test_fold = y[train_idx], y[test_idx]
            X_benign = X_train_fold[y_train_fold == 0]

            for name in self.models:
                if name == "Isolation Forest":
                    m = IsolationForestDetector()
                elif name == "LOF":
                    m = LOFDetector()
                else:
                    m = OCSVMDetector()

                m.fit(X_benign)
                y_pred = m.predict(X_test_fold)
                fold_f1 = f1_score(y_test_fold, y_pred, zero_division=0)
                cv_results[name].append(fold_f1)

        cv_summary = {}
        for name, scores in cv_results.items():
            cv_summary[name] = {
                "mean_f1": float(np.mean(scores)),
                "std_f1": float(np.std(scores)),
                "fold_scores": scores,
            }
            logger.info(f"  {name}: F1 = {np.mean(scores):.4f} "
                         f"(+/- {np.std(scores):.4f})")
        return cv_summary

    def feature_importance_experiment(self, X_train, y_train, X_test, y_test,
                                      feature_steps=None):
        """
        Test model performance with increasing number of features.
        Produces F1 vs Number of Features data for plotting.
        """
        if feature_steps is None:
            max_f = X_train.shape[1]
            feature_steps = sorted(set(
                [2, 5, 7, 10, 13, 15, 18, 20, 25, 30, 35, 40, max_f]
            ))
            feature_steps = [s for s in feature_steps if s <= max_f]

        logger.info(f"\nFeature importance experiment: steps = {feature_steps}")
        results = {name: [] for name in self.models}
        benign_mask = y_train == 0

        for n_feat in feature_steps:
            X_tr = X_train[:, :n_feat]
            X_te = X_test[:, :n_feat]
            X_benign = X_tr[benign_mask]

            for name in self.models:
                if name == "Isolation Forest":
                    m = IsolationForestDetector()
                elif name == "LOF":
                    m = LOFDetector(n_neighbors=min(80, max(5, X_benign.shape[0] // 10)))
                else:
                    m = OCSVMDetector()

                try:
                    m.fit(X_benign)
                    y_pred = m.predict(X_te)
                    f1 = f1_score(y_test, y_pred, zero_division=0)
                except Exception as e:
                    logger.warning(f"  {name} failed with {n_feat} features: {e}")
                    f1 = 0.0

                results[name].append({"n_features": n_feat, "f1": f1})
                logger.info(f"  {name} | {n_feat} features | F1 = {f1:.4f}")

        return results

    def get_comparison_table(self):
        """Return a formatted comparison DataFrame."""
        rows = []
        for name, metrics in self.results.items():
            rows.append({
                "Model": name,
                "Accuracy": f"{metrics['accuracy']:.4f}",
                "Precision": f"{metrics['precision']:.4f}",
                "Recall": f"{metrics['recall']:.4f}",
                "F1-Score": f"{metrics['f1_score']:.4f}",
                "FPR": f"{metrics['fpr']:.4f}",
                "ROC-AUC": f"{metrics.get('roc_auc', 'N/A')}",
                "Train Time (s)": f"{metrics['train_time_s']:.2f}",
                "Predict Time (s)": f"{metrics['predict_time_s']:.2f}",
            })
        return pd.DataFrame(rows)

    def save_results(self, output_dir):
        """Save all results to files."""
        os.makedirs(output_dir, exist_ok=True)

        comparison = self.get_comparison_table()
        comparison.to_csv(os.path.join(output_dir, "model_comparison.csv"), index=False)

        with open(os.path.join(output_dir, "model_metrics.json"), "w") as f:
            serializable = {}
            for name, metrics in self.results.items():
                m = {k: v for k, v in metrics.items()
                     if k != "classification_report"}
                serializable[name] = m
            json.dump(serializable, f, indent=2, default=str)

        if self.roc_data:
            with open(os.path.join(output_dir, "roc_data.json"), "w") as f:
                json.dump(self.roc_data, f)

        for name, metrics in self.results.items():
            report_path = os.path.join(
                output_dir,
                f"{name.lower().replace(' ', '_').replace('-', '_')}_report.txt"
            )
            with open(report_path, "w") as f:
                f.write(f"=== {name} Classification Report ===\n\n")
                f.write(metrics["classification_report"])
                f.write(f"\nConfusion Matrix:\n{metrics['confusion_matrix']}\n")

        logger.info(f"  Results saved to {output_dir}")

    def save_models(self, model_dir):
        """Save all trained models."""
        os.makedirs(model_dir, exist_ok=True)
        for name, model in self.models.items():
            filename = name.lower().replace(" ", "_").replace("-", "_") + ".pkl"
            model.save(os.path.join(model_dir, filename))


def main():
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s")

    parser = argparse.ArgumentParser(description="Train and compare AI models")
    parser.add_argument("--data-dir", required=True,
                        help="Directory with preprocessed .npy files")
    parser.add_argument("--output-dir", default="models",
                        help="Directory to save models and results")
    args = parser.parse_args()

    from ..preprocessing.pipeline import IDSPreprocessor
    (X_train, y_train), (X_val, y_val), (X_test, y_test) = \
        IDSPreprocessor.load_preprocessed(args.data_dir)

    comparison = ModelComparison()
    comparison.train_all(X_train, y_train)
    comparison.evaluate_all(X_test, y_test)

    table = comparison.get_comparison_table()
    print("\n" + "=" * 80)
    print("MODEL COMPARISON RESULTS")
    print("=" * 80)
    print(table.to_string(index=False))

    comparison.save_results(args.output_dir)
    comparison.save_models(args.output_dir)


if __name__ == "__main__":
    main()
