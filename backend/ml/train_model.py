from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from scipy.stats import pearsonr
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ml.data_preprocessing import grouped_train_val_test_split, load_and_clean_dataset_a  # noqa: E402
from ml.evaluation import cluster_error_breakdown, regression_metrics  # noqa: E402
from ml.feature_extraction import FEATURE_COLUMNS, extract_feature_matrix, fit_tfidf_vectorizer  # noqa: E402

SAVED_MODELS_DIR = BACKEND_DIR / "ml" / "saved_models"
MODEL_BUNDLE_PATH = SAVED_MODELS_DIR / "ats_model.pkl"
METADATA_PATH = SAVED_MODELS_DIR / "model_metadata.json"

TRANSPARENT_WEIGHTS = {
    "skill_match_percent": 0.30,
    "required_skill_coverage": 0.15,
    "semantic_similarity": 0.25,
    "project_relevance": 0.12,
    "structure_score": 0.08,
    "education_alignment": 0.05,
    "experience_alignment": 0.05,
}


def train_and_evaluate() -> dict:
    """Train RandomForestRegressor and LinearRegression on resume-grouped Dataset A splits."""
    SAVED_MODELS_DIR.mkdir(parents=True, exist_ok=True)
    df = load_and_clean_dataset_a()

    train_df, val_df, test_df = grouped_train_val_test_split(df, group_col="resume_group", random_state=42)

    # Fit TF-IDF strictly on training resumes and training jobs
    vectorizer = fit_tfidf_vectorizer(train_df["resume_text"].tolist(), train_df["job_text"].tolist())

    X_train = extract_feature_matrix(train_df["resume_text"].tolist(), train_df["job_text"].tolist(), vectorizer)
    y_train = train_df["ats_score"].to_numpy()

    X_val = extract_feature_matrix(val_df["resume_text"].tolist(), val_df["job_text"].tolist(), vectorizer)
    y_val = val_df["ats_score"].to_numpy()

    X_test = extract_feature_matrix(test_df["resume_text"].tolist(), test_df["job_text"].tolist(), vectorizer)
    y_test = test_df["ats_score"].to_numpy()

    # Train Linear Regression baseline
    lr = LinearRegression()
    lr.fit(X_train, y_train)
    lr_val_metrics = regression_metrics(y_val, np.clip(lr.predict(X_val), 0, 100))
    lr_test_metrics = regression_metrics(y_test, np.clip(lr.predict(X_test), 0, 100))

    # Train RandomForestRegressor
    rf = RandomForestRegressor(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=5,
        random_state=42,
        n_jobs=-1,
    )
    rf.fit(X_train, y_train)
    rf_val_pred = np.clip(rf.predict(X_val), 0, 100)
    rf_test_pred = np.clip(rf.predict(X_test), 0, 100)
    rf_val_metrics = regression_metrics(y_val, rf_val_pred)
    rf_test_metrics = regression_metrics(y_test, rf_test_pred)

    # Stricter unseen-job generalization evaluation (grouped by job_group)
    j_train_df, _, j_test_df = grouped_train_val_test_split(df, group_col="job_group", random_state=42)
    j_vec = fit_tfidf_vectorizer(j_train_df["resume_text"].tolist(), j_train_df["job_text"].tolist())
    j_X_train = extract_feature_matrix(j_train_df["resume_text"].tolist(), j_train_df["job_text"].tolist(), j_vec)
    j_y_train = j_train_df["ats_score"].to_numpy()
    j_X_test = extract_feature_matrix(j_test_df["resume_text"].tolist(), j_test_df["job_text"].tolist(), j_vec)
    j_y_test = j_test_df["ats_score"].to_numpy()

    j_lr = LinearRegression().fit(j_X_train, j_y_train)
    j_rf = RandomForestRegressor(n_estimators=150, max_depth=12, min_samples_leaf=5, random_state=42, n_jobs=-1).fit(
        j_X_train, j_y_train
    )
    unseen_job_metrics = {
        "train_rows": len(j_train_df),
        "test_rows": len(j_test_df),
        "unique_test_jobs": int(j_test_df["job_group"].nunique()),
        "random_forest": regression_metrics(j_y_test, np.clip(j_rf.predict(j_X_test), 0, 100)),
        "linear_regression": regression_metrics(j_y_test, np.clip(j_lr.predict(j_X_test), 0, 100)),
    }

    # Check if semantic similarity dominates the target
    sem_idx = FEATURE_COLUMNS.index("semantic_similarity")
    sem_corr, _ = pearsonr(X_test[:, sem_idx], y_test)
    sem_corr = round(float(sem_corr), 4)

    cluster_eval = cluster_error_breakdown(y_test, rf_test_pred, test_df["original_label"].astype(str).tolist())

    # Honest model selection rule per Dataset Inspection Report:
    # Random Forest is used in production only if it outperforms Linear Regression on grouped-test MAE
    # AND shows meaningful generalization (R2 >= 0.15). Otherwise fall back to documented transparent baseline.
    rf_beats_lr = rf_test_metrics["mae"] < lr_test_metrics["mae"]
    rf_generalizes = rf_test_metrics["r2"] >= 0.15
    if rf_beats_lr and rf_generalizes:
        production_method = "random_forest"
        selection_reason = (
            f"RandomForestRegressor outperformed LinearRegression on resume-grouped test MAE "
            f"({rf_test_metrics['mae']} vs {lr_test_metrics['mae']}) with R2={rf_test_metrics['r2']}."
        )
    else:
        production_method = "transparent_baseline"
        selection_reason = (
            f"RandomForestRegressor did not reliably outperform LinearRegression or generalize cleanly on "
            f"resume-grouped split (RF MAE={rf_test_metrics['mae']}, R2={rf_test_metrics['r2']} vs "
            f"LR MAE={lr_test_metrics['mae']}, R2={lr_test_metrics['r2']}). Using documented weighted baseline."
        )

    bundle = {
        "vectorizer": vectorizer,
        "random_forest": rf,
        "linear_regression": lr,
        "feature_columns": FEATURE_COLUMNS,
        "transparent_weights": TRANSPARENT_WEIGHTS,
        "production_method": production_method,
        "model_version": "ats-rf-v1.0.0",
    }
    joblib.dump(bundle, MODEL_BUNDLE_PATH)

    metadata = {
        "model_version": "ats-rf-v1.0.0",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": "resume-ats-score-v1-en (Dataset A pooled train+validation, grouped by resume_group)",
        "semantic_encoder": "TF-IDF cosine (sentence-transformers offline fallback)",
        "rows_after_cleaning": len(df),
        "split_sizes": {"train": len(train_df), "validation": len(val_df), "test": len(test_df)},
        "unique_resume_groups": {
            "train": int(train_df["resume_group"].nunique()),
            "validation": int(val_df["resume_group"].nunique()),
            "test": int(test_df["resume_group"].nunique()),
        },
        "feature_columns": FEATURE_COLUMNS,
        "random_forest": {"validation": rf_val_metrics, "test": rf_test_metrics},
        "linear_regression": {"validation": lr_val_metrics, "test": lr_test_metrics},
        "unseen_job_test_subset": unseen_job_metrics,
        "cluster_error_breakdown": cluster_eval,
        "tfidf_similarity_pearson_with_target": sem_corr,
        "production_method": production_method,
        "selection_reason": selection_reason,
        "transparent_weights": TRANSPARENT_WEIGHTS,
        "disclaimer": (
            "Dataset A ats_score values are algorithmically generated semantic similarity scores, not "
            "employer-validated ATS decisions. Application scores are compatibility estimates only."
        ),
    }
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    report = train_and_evaluate()
    print(json.dumps(report, indent=2))
