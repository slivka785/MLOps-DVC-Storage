"""Leakage-aware phishing-message training with grouped splits, TF-IDF, Logistic Regression and MLflow."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
import yaml

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score,
    classification_report, confusion_matrix, f1_score, fbeta_score,
    matthews_corrcoef, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]


def git_revision() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
            text=True, stderr=subprocess.DEVNULL,
        ).strip()
    except Exception:
        return "working-tree"


def validate_dataset(df: pd.DataFrame, cfg: dict):
    """Validate the source dataset; never silently discard malformed rows."""
    required = {"text", "label", "family_id"}
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")
    if df[list(required)].isna().any().any():
        counts = df[list(required)].isna().sum()
        raise ValueError(f"Missing values: {counts[counts > 0].to_dict()}")

    df = df.copy()
    df["text"] = df["text"].astype(str)
    df["family_id"] = df["family_id"].astype(str)
    if df["text"].str.strip().eq("").any():
        raise ValueError("Empty or whitespace-only message text found.")
    if df["family_id"].str.strip().eq("").any():
        raise ValueError("Empty family_id found.")

    labels = pd.to_numeric(df["label"], errors="raise")
    if not set(labels.unique()).issubset({0, 1}):
        raise ValueError(f"Labels must be binary 0/1; found {sorted(labels.unique())}")
    df["label"] = labels.astype(int)

    expected = {0: int(cfg["legitimate_count"]), 1: int(cfg["phishing_count"])}
    actual = {int(k): int(v) for k, v in df["label"].value_counts().to_dict().items()}
    if len(df) != int(cfg["dataset_size"]) or actual != expected:
        raise ValueError(
            f"Expected {cfg['dataset_size']} rows and class counts {expected}; "
            f"got {len(df)} rows and {actual}."
        )
    if df["text"].duplicated().any():
        raise ValueError(
            f"Found {int(df['text'].duplicated().sum())} duplicate message texts."
        )

    family_label_counts = df.groupby("family_id")["label"].nunique()
    mixed = family_label_counts[family_label_counts > 1]
    if not mixed.empty:
        raise ValueError(f"Families with multiple labels: {mixed.index.tolist()[:10]}")

    return df, df["label"], df["family_id"]


def grouped_splits(y, groups, seed):
    """Deterministic stratified 60/20/20 split that keeps every family intact."""
    y = np.asarray(y, dtype=int)
    groups = np.asarray(groups)
    if len(y) != len(groups):
        raise ValueError("y and groups have different lengths")

    group_to_indices = {}
    for idx, group in enumerate(groups):
        group_to_indices.setdefault(group, []).append(idx)

    buckets = {}
    for group, indices in group_to_indices.items():
        labels = np.unique(y[indices])
        if len(labels) != 1:
            raise ValueError(f"Family {group} contains multiple labels")
        buckets.setdefault((int(labels[0]), len(indices)), []).append(group)

    rng = np.random.default_rng(seed)
    ratios = np.array([0.60, 0.20, 0.20])
    split_indices = [[], [], []]

    for key in sorted(buckets):
        family_ids = np.asarray(buckets[key], dtype=object)
        rng.shuffle(family_ids)
        raw_counts = ratios * len(family_ids)
        counts = np.floor(raw_counts).astype(int)
        remainder = len(family_ids) - int(counts.sum())
        order = np.argsort(-(raw_counts - counts), kind="stable")
        counts[order[:remainder]] += 1

        start = 0
        for split_id, count in enumerate(counts):
            for family in family_ids[start:start + count]:
                split_indices[split_id].extend(group_to_indices[family])
            start += count

    result = tuple(
        np.asarray(sorted(indices), dtype=int) for indices in split_indices
    )
    group_sets = []
    for name, indices in zip(("TRAIN", "VALIDATION", "TEST"), result):
        if len(indices) == 0:
            raise ValueError(f"{name} split is empty.")
        if len(np.unique(y[indices])) != 2:
            raise ValueError(f"{name} split does not contain both classes.")
        group_sets.append(set(groups[indices]))

    if any(
        group_sets[i] & group_sets[j]
        for i in range(3) for j in range(i + 1, 3)
    ):
        raise RuntimeError("Template-family leakage detected between splits.")
    return result


def choose_threshold(y_true, probabilities):
    """Select threshold on validation only; F2 prioritizes phishing recall."""
    candidates = np.unique(np.r_[np.linspace(0.10, 0.90, 81), 0.5])
    scored = []
    for threshold in candidates:
        pred = (probabilities >= threshold).astype(int)
        scored.append((
            fbeta_score(y_true, pred, beta=2, zero_division=0),
            recall_score(y_true, pred, zero_division=0),
            -abs(threshold - 0.5),
            float(threshold),
        ))
    return max(scored)[3]


def metric_pack(y_true, probabilities, threshold):
    pred = (probabilities >= threshold).astype(int)
    return {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(y_true, pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, pred)),
        "precision": float(precision_score(y_true, pred, zero_division=0)),
        "recall": float(recall_score(y_true, pred, zero_division=0)),
        "specificity": float(
            recall_score(1 - np.asarray(y_true), 1 - pred, zero_division=0)
        ),
        "f1": float(f1_score(y_true, pred, zero_division=0)),
        "f2": float(fbeta_score(y_true, pred, beta=2, zero_division=0)),
        "mcc": float(matthews_corrcoef(y_true, pred)),
        "pr_auc": float(average_precision_score(y_true, probabilities)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
    }


def split_summary(df, indices):
    part = df.iloc[indices]
    counts = part["label"].value_counts().to_dict()
    return {
        "messages": int(len(part)),
        "families": int(part["family_id"].nunique()),
        "class_counts": {str(k): int(v) for k, v in counts.items()},
    }


def make_pipeline(cfg, random_state, class_weight=None):
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(int(cfg["ngram_min"]), int(cfg["ngram_max"])),
            min_df=int(cfg["min_df"]),
            max_features=int(cfg["max_features"]),
            sublinear_tf=True,
            strip_accents=None,
        )),
        ("classifier", LogisticRegression(
            max_iter=2000,
            solver="liblinear",
            random_state=int(random_state),
            class_weight=class_weight,
        )),
    ])


def main():
    parser = argparse.ArgumentParser(
        description="Train/evaluate a phishing classifier with family-grouped splits."
    )
    parser.add_argument("--data", default=str(ROOT / "data" / "messages.csv"))
    parser.add_argument("--model", default=str(ROOT / "models" / "phishing_pipeline.joblib"))
    parser.add_argument("--metrics", default=str(ROOT / "reports" / "metrics.json"))
    args = parser.parse_args()

    cfg = yaml.safe_load(
        (ROOT / "params.yaml").read_text(encoding="utf-8")
    )["model"]
    df, y, groups = validate_dataset(pd.read_csv(args.data), cfg)

    train_idx, val_idx, test_idx = grouped_splits(
        y, groups, int(cfg["random_state"])
    )
    split_info = {
        name: split_summary(df, idx)
        for name, idx in {
            "train": train_idx, "validation": val_idx, "test": test_idx
        }.items()
    }

    train_family_labels = df.iloc[train_idx].groupby("family_id")["label"].first()
    min_train_class_families = int(train_family_labels.value_counts().min())
    n_splits = 4
    if min_train_class_families < n_splits:
        raise ValueError(
            f"Training partition has fewer than {n_splits} families in a class; "
            "cannot run StratifiedGroupKFold safely."
        )

    pipeline = make_pipeline(cfg, cfg["random_state"])
    cv = StratifiedGroupKFold(
        n_splits=n_splits, shuffle=True,
        random_state=int(cfg["random_state"]) + 2,
    )
    search = GridSearchCV(
        estimator=pipeline,
        param_grid={
            "classifier__C": cfg["c_values"],
            "classifier__class_weight": [None, "balanced"],
        },
        scoring="average_precision",
        cv=cv,
        n_jobs=-1,
        refit=True,
        return_train_score=True,
        error_score="raise",
    )
    search.fit(
        df["text"].iloc[train_idx],
        y.iloc[train_idx],
        groups=groups.iloc[train_idx],
    )
    best_model = search.best_estimator_

    # Threshold selection and diagnostic comparisons use validation, not test.
    val_probs = best_model.predict_proba(df["text"].iloc[val_idx])[:, 1]
    threshold = choose_threshold(y.iloc[val_idx], val_probs)
    validation_metrics = metric_pack(y.iloc[val_idx], val_probs, threshold)

    validation_comparison = []
    best_c = float(search.best_params_["classifier__C"])
    for class_weight in (None, "balanced"):
        comparison_model = make_pipeline(
            cfg, cfg["random_state"], class_weight=class_weight
        )
        comparison_model.set_params(classifier__C=best_c)
        comparison_model.fit(df["text"].iloc[train_idx], y.iloc[train_idx])
        probs = comparison_model.predict_proba(df["text"].iloc[val_idx])[:, 1]
        validation_comparison.append({
            "class_weight": class_weight or "none",
            **metric_pack(y.iloc[val_idx], probs, 0.5),
        })

    # The independent holdout test is evaluated once after model selection.
    test_probs = best_model.predict_proba(df["text"].iloc[test_idx])[:, 1]
    test_metrics = metric_pack(y.iloc[test_idx], test_probs, threshold)
    default_test_metrics = metric_pack(y.iloc[test_idx], test_probs, 0.5)
    test_pred = (test_probs >= threshold).astype(int)
    cm = confusion_matrix(y.iloc[test_idx], test_pred, labels=[0, 1])

    model_path = Path(args.model)
    metrics_path = Path(args.metrics)
    threshold_path = model_path.parent / "decision_threshold.json"
    confusion_csv = ROOT / "reports" / "confusion_matrix.csv"
    confusion_png = ROOT / "reports" / "confusion_matrix.png"
    classification_path = ROOT / "reports" / "classification_report.json"
    for path in (
        model_path, metrics_path, threshold_path,
        confusion_csv, confusion_png, classification_path,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)

    joblib.dump(best_model, model_path)
    threshold_path.write_text(json.dumps({
        "threshold": float(threshold),
        "selection_metric": "F2 on validation only",
        "positive_class": "phishing",
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    pd.DataFrame(
        cm,
        index=["true_legitimate", "true_phishing"],
        columns=["pred_legitimate", "pred_phishing"],
    ).to_csv(confusion_csv)

    class_report = classification_report(
        y.iloc[test_idx], test_pred, labels=[0, 1],
        target_names=["legitimate", "phishing"],
        output_dict=True, zero_division=0,
    )
    classification_path.write_text(
        json.dumps(class_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    fig, ax = plt.subplots(figsize=(5, 4))
    ax.imshow(cm)
    ax.set_title("Confusion matrix — grouped holdout")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    ax.set_xticks([0, 1], labels=["legitimate", "phishing"])
    ax.set_yticks([0, 1], labels=["legitimate", "phishing"])
    for (row, col), value in np.ndenumerate(cm):
        ax.text(col, row, str(value), ha="center", va="center")
    fig.tight_layout()
    fig.savefig(confusion_png, dpi=150)
    plt.close(fig)

    mlflow.set_tracking_uri(
        os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
    )
    mlflow.set_experiment("phishing-message-classifier")
    try:
        mlflow.set_system_metrics_sampling_interval(1)
        mlflow.set_system_metrics_samples_before_logging(1)
    except Exception:
        pass

    report = {}
    with mlflow.start_run(
        run_name="grouped_tfidf_logreg_90_10",
        log_system_metrics=True,
    ) as run:
        mlflow.log_params({
            "algorithm": "TF-IDF + LogisticRegression",
            "best_params": json.dumps(search.best_params_),
            "cv": f"StratifiedGroupKFold({n_splits})",
            "split": "grouped 60/20/20 train/validation/test",
            "threshold_metric": "F2 validation",
            "dataset_rows": len(df),
            "phishing_share": float(y.mean()),
            "feature_ngrams": f"{cfg['ngram_min']}-{cfg['ngram_max']}",
            "random_state": int(cfg["random_state"]),
        })
        mlflow.log_metrics({
            f"test_{key}": value for key, value in test_metrics.items()
        })
        mlflow.log_metrics({
            f"test_default_threshold_{key}": value
            for key, value in default_test_metrics.items()
            if key != "threshold"
        })
        mlflow.log_metrics({
            f"validation_{key}": value
            for key, value in validation_metrics.items()
        })
        mlflow.set_tags({
            "dataset": Path(args.data).name,
            "git_revision": git_revision(),
            "positive_class": "phishing",
            "split_group": "family_id",
            "synthetic_data": "true",
        })
        mlflow.sklearn.log_model(best_model, artifact_path="model")
        for artifact in (confusion_png, confusion_csv, classification_path, threshold_path):
            mlflow.log_artifact(str(artifact))

        report = {
            "run_id": run.info.run_id,
            "model": "TF-IDF + LogisticRegression",
            "best_params": search.best_params_,
            "cv_best_average_precision": float(search.best_score_),
            "dataset": {
                "rows": int(len(df)),
                "class_counts": {
                    str(k): int(v) for k, v in y.value_counts().to_dict().items()
                },
                "unique_texts": int(df["text"].nunique()),
                "families": int(groups.nunique()),
                "synthetic": True,
            },
            "splits": split_info,
            "family_isolation": True,
            "threshold_selected_on_validation": float(threshold),
            "validation_metrics": validation_metrics,
            "validation_class_weight_comparison_at_0_5": validation_comparison,
            "test_metrics": test_metrics,
            "test_metrics_at_default_0_5": default_test_metrics,
            "confusion_matrix": cm.tolist(),
            "limitations": (
                "Synthetic educational dataset; metrics are not evidence of "
                "real-world production accuracy."
            ),
        }
        mlflow.log_dict(report, "reports/training_report.json")

    # Registry failure is recorded without discarding the successful training run.
    try:
        client = mlflow.tracking.MlflowClient()
        registry_name = "phishing-message-classifier"
        try:
            client.get_registered_model(registry_name)
        except Exception:
            client.create_registered_model(registry_name)
        version = client.create_model_version(
            name=registry_name,
            source=f"runs:/{report['run_id']}/model",
            run_id=report["run_id"],
        )
        report["registered_model_version"] = str(version.version)
    except Exception as exc:
        report["registry_status"] = "not_registered"
        report["registry_error"] = str(exc)

    metrics_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
