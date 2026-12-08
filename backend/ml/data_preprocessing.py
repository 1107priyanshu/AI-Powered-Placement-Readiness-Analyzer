from __future__ import annotations

import hashlib
import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from core.config import ROOT_DIR

DATASETS_DIR = ROOT_DIR / "datasets"


def normalize_text(text: str) -> str:
    """Normalize whitespace while preserving case for acronym detection."""
    return re.sub(r"\s+", " ", str(text or "")).strip()


def text_hash(text: str) -> str:
    return hashlib.sha256(normalize_text(text).lower().encode("utf-8")).hexdigest()[:16]


def load_and_clean_dataset_a(datasets_dir: Path | None = None) -> pd.DataFrame:
    """Load Dataset A (train.csv + validation.csv), split on SEP, clean, and assign group hashes."""
    base = datasets_dir or DATASETS_DIR
    frames = []
    for fname in ("train.csv", "validation.csv"):
        fpath = base / fname
        if not fpath.exists():
            raise FileNotFoundError(f"Missing Dataset A file: {fpath}")
        df = pd.read_csv(fpath)
        df["source_split"] = fname
        frames.append(df)

    combined = pd.concat(frames, ignore_index=True)

    # Split text on first ' SEP '
    split_cols = combined["text"].astype(str).str.split(" SEP ", n=1, expand=True)
    combined["resume_text"] = split_cols[0].map(normalize_text)
    combined["job_text"] = split_cols[1].fillna("").map(normalize_text)

    # Drop short/corrupt fragments (< 200 chars)
    combined = combined[
        (combined["resume_text"].str.len() >= 200) & (combined["job_text"].str.len() >= 200)
    ].copy()

    # Deduplicate exact (resume_text, job_text) pairs
    combined["pair_hash"] = (combined["resume_text"] + "||" + combined["job_text"]).map(text_hash)
    combined = combined.drop_duplicates(subset=["pair_hash"]).reset_index(drop=True)

    combined["resume_group"] = combined["resume_text"].map(text_hash)
    combined["job_group"] = combined["job_text"].map(text_hash)
    combined["ats_score"] = combined["ats_score"].astype(float)

    # Explicitly keep original_label only for cluster diagnostic reporting, NEVER as feature
    return combined[
        ["resume_text", "job_text", "ats_score", "original_label", "resume_group", "job_group", "source_split"]
    ]


def grouped_train_val_test_split(
    df: pd.DataFrame,
    group_col: str = "resume_group",
    train_size: float = 0.70,
    val_size: float = 0.15,
    random_state: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split dataframe by group_col so no group appears in more than one split."""
    gss1 = GroupShuffleSplit(n_splits=1, test_size=(1.0 - train_size), random_state=random_state)
    train_idx, temp_idx = next(gss1.split(df, df["ats_score"], groups=df[group_col]))
    train_df = df.iloc[train_idx].reset_index(drop=True)
    temp_df = df.iloc[temp_idx].reset_index(drop=True)

    relative_test_size = 1.0 - (val_size / (1.0 - train_size))
    gss2 = GroupShuffleSplit(n_splits=1, test_size=relative_test_size, random_state=random_state)
    val_idx, test_idx = next(gss2.split(temp_df, temp_df["ats_score"], groups=temp_df[group_col]))
    val_df = temp_df.iloc[val_idx].reset_index(drop=True)
    test_df = temp_df.iloc[test_idx].reset_index(drop=True)

    return train_df, val_df, test_df
