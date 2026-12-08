from __future__ import annotations

import numpy as np
from scipy.stats import pearsonr
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute MAE, RMSE, R2, and Pearson correlation."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(root_mean_squared_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred))
    if np.std(y_true) > 1e-9 and np.std(y_pred) > 1e-9:
        corr, _ = pearsonr(y_true, y_pred)
        pearson = float(corr)
    else:
        pearson = 0.0
    return {
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "r2": round(r2, 4),
        "pearson_r": round(pearson, 4),
    }


def cluster_error_breakdown(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    labels: list[str],
) -> dict[str, dict[str, float]]:
    """Evaluate error inside each Dataset A cluster (No Fit, Potential Fit, Good Fit)."""
    out: dict[str, dict[str, float]] = {}
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    labels_arr = np.asarray(labels)
    for label in sorted(set(labels)):
        mask = labels_arr == label
        if int(mask.sum()) < 3:
            continue
        out[label] = {
            "count": int(mask.sum()),
            "mae": round(float(mean_absolute_error(y_true[mask], y_pred[mask])), 4),
            "mean_true": round(float(y_true[mask].mean()), 2),
            "mean_pred": round(float(y_pred[mask].mean()), 2),
        }
    return out
