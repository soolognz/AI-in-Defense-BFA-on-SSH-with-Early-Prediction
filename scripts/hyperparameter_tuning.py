#!/usr/bin/env python3
"""
Hyperparameter Tuning Script for Isolation Forest and Dynamic Threshold.

Performs grid search over:
  - IF: n_estimators, max_samples, contamination
  - Dynamic Threshold: alpha, k

Outputs: best parameters and performance comparison CSV.
"""

import itertools
import logging
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.models.isolation_forest import IsolationForestDetector
from src.detection.dynamic_threshold import DynamicThresholdEngine
from src.preprocessing.pipeline import IDSPreprocessor

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def tune_isolation_forest(X_train, y_train, X_val, y_val):
    """Grid search for Isolation Forest hyperparameters."""
    param_grid = {
        "n_estimators": [50, 100, 200],
        "max_samples": [128, 256, 512],
        "contamination": [0.01, 0.05, 0.1, "auto"],
    }

    X_benign = X_train[y_train == 0]
    results = []

    keys = list(param_grid.keys())
    combos = list(itertools.product(*param_grid.values()))
    logger.info(f"Testing {len(combos)} parameter combinations for IF...")

    for combo in combos:
        params = dict(zip(keys, combo))
        try:
            detector = IsolationForestDetector(**params)
            detector.fit(X_benign)
            y_pred = detector.predict(X_val)
            f1 = f1_score(y_val, y_pred, zero_division=0)
            results.append({**params, "f1_score": f1,
                            "train_time": detector.train_time})
            logger.info(f"  {params} -> F1={f1:.4f}")
        except Exception as e:
            logger.warning(f"  {params} -> Error: {e}")

    results_df = pd.DataFrame(results).sort_values("f1_score", ascending=False)
    best = results_df.iloc[0]
    logger.info(f"\nBest IF params: {best.to_dict()}")
    return results_df, best


def tune_dynamic_threshold(events, ground_truth_attacks):
    """Grid search for Dynamic Threshold parameters."""
    param_grid = {
        "alpha": [0.1, 0.2, 0.3, 0.5],
        "k": [2.0, 2.5, 3.0, 3.5],
    }

    results = []
    keys = list(param_grid.keys())
    combos = list(itertools.product(*param_grid.values()))
    logger.info(f"Testing {len(combos)} parameter combinations for DT...")

    for combo in combos:
        params = dict(zip(keys, combo))
        engine = DynamicThresholdEngine(**params, window_size=60)

        tp = fp = fn = tn = 0
        for event in events:
            result = engine.process_event(**event)
            is_true_attack = event["ip"] in ground_truth_attacks
            if result.is_attack_predicted and is_true_attack:
                tp += 1
            elif result.is_attack_predicted and not is_true_attack:
                fp += 1
            elif not result.is_attack_predicted and is_true_attack:
                fn += 1
            else:
                tn += 1

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0

        results.append({**params, "f1": f1, "precision": precision,
                        "recall": recall, "fpr": fpr})
        logger.info(f"  {params} -> F1={f1:.4f}, FPR={fpr:.4f}")

    results_df = pd.DataFrame(results).sort_values("f1", ascending=False)
    best = results_df.iloc[0]
    logger.info(f"\nBest DT params: {best.to_dict()}")
    return results_df, best


def main():
    data_dir = "data"
    output_dir = "models"
    os.makedirs(output_dir, exist_ok=True)

    logger.info("Loading preprocessed data...")
    (X_train, y_train), (X_val, y_val), (X_test, y_test) = \
        IDSPreprocessor.load_preprocessed(data_dir)

    # Tune Isolation Forest
    logger.info("\n" + "=" * 60)
    logger.info("TUNING ISOLATION FOREST")
    logger.info("=" * 60)
    if_results, if_best = tune_isolation_forest(X_train, y_train, X_val, y_val)
    if_results.to_csv(os.path.join(output_dir, "if_tuning_results.csv"), index=False)

    # Tune Dynamic Threshold with synthetic events
    logger.info("\n" + "=" * 60)
    logger.info("TUNING DYNAMIC THRESHOLD")
    logger.info("=" * 60)
    import time
    base_time = time.time()
    events = []
    # Normal events
    for i in range(30):
        events.append({"ip": "192.168.1.10", "timestamp": base_time + i * 3,
                        "anomaly_score": 0.05 + np.random.random() * 0.1,
                        "username": "admin"})
    # Attack events
    for i in range(15):
        events.append({"ip": "10.0.0.99", "timestamp": base_time + 90 + i * 1.5,
                        "anomaly_score": 0.5 + i * 0.03,
                        "username": f"user{i}"})

    ground_truth_attacks = {"10.0.0.99"}
    dt_results, dt_best = tune_dynamic_threshold(events, ground_truth_attacks)
    dt_results.to_csv(os.path.join(output_dir, "dt_tuning_results.csv"), index=False)

    logger.info("\n" + "=" * 60)
    logger.info("TUNING COMPLETE")
    logger.info("=" * 60)
    logger.info(f"Best IF:  n_estimators={if_best.get('n_estimators')}, "
                f"max_samples={if_best.get('max_samples')}, "
                f"contamination={if_best.get('contamination')} -> "
                f"F1={if_best['f1_score']:.4f}")
    logger.info(f"Best DT:  alpha={dt_best.get('alpha')}, "
                f"k={dt_best.get('k')} -> F1={dt_best['f1']:.4f}")


if __name__ == "__main__":
    main()
