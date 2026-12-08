from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from ml.feature_extraction import FEATURE_COLUMNS, compute_semantic_similarity_batch, extract_pair_features

SAVED_MODELS_DIR = Path(__file__).resolve().parent / "saved_models"
MODEL_BUNDLE_PATH = SAVED_MODELS_DIR / "ats_model.pkl"
METADATA_PATH = SAVED_MODELS_DIR / "model_metadata.json"

DEFAULT_WEIGHTS = {
    "skill_match_percent": 0.30,
    "required_skill_coverage": 0.15,
    "semantic_similarity": 0.25,
    "project_relevance": 0.12,
    "structure_score": 0.08,
    "education_alignment": 0.05,
    "experience_alignment": 0.05,
}


@lru_cache(maxsize=1)
def load_model_bundle() -> dict | None:
    if not MODEL_BUNDLE_PATH.exists():
        return None
    try:
        return joblib.load(MODEL_BUNDLE_PATH)
    except Exception:
        return None


@lru_cache(maxsize=1)
def load_model_metadata() -> dict | None:
    if not METADATA_PATH.exists():
        return None
    try:
        return json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    except Exception:
        return None


def is_model_loaded() -> bool:
    return load_model_bundle() is not None


def _ad_hoc_tfidf_similarity(resume_text: str, job_text: str) -> float:
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    try:
        mat = vec.fit_transform([resume_text, job_text])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0]) * 100.0
        return round(max(0.0, min(100.0, sim)), 2)
    except ValueError:
        return 0.0


def _weighted_baseline_score(features: dict, weights: dict[str, float]) -> float:
    total = sum(float(features[k]) * w for k, w in weights.items() if k in features)
    return round(max(0.0, min(100.0, total)), 2)


def _generate_recommendations(features: dict, skill_cmp: dict) -> list[str]:
    recs: list[str] = []
    missing = skill_cmp.get("missing") or []
    partial = skill_cmp.get("partial") or []

    if missing:
        top_missing = ", ".join(missing[:5])
        recs.append(f"Build hands-on projects or coursework covering missing required skills: {top_missing}.")
    if partial:
        top_partial = ", ".join(partial[:4])
        recs.append(f"Bridge partially matched tools by explicitly demonstrating {top_partial} in bullet points.")
    if features["project_relevance"] < 65:
        recs.append("Tailor your project descriptions with concrete technical outcomes and keywords from the job posting.")
    if features["structure_score"] < 80:
        recs.append("Ensure standard ATS-readable sections are clearly titled: Summary, Skills, Education, Experience, and Projects.")
    if features["semantic_similarity"] < 45:
        recs.append("Align your resume phrasing with the responsibilities and domain terminology in the job description.")
    if not recs:
        recs.append("Your resume covers the core requirements well; practice mock interview scenarios to reinforce depth.")
    return recs


def predict_compatibility(
    resume_text: str,
    job_text: str,
    resume_skills: list[str] | None = None,
    job_required_skills: list[str] | None = None,
    job_preferred_skills: list[str] | None = None,
) -> dict:
    """Compute explainable resume/job compatibility estimate and feature breakdown."""
    bundle = load_model_bundle()
    metadata = load_model_metadata() or {}

    if bundle is not None:
        vectorizer = bundle["vectorizer"]
        sem_sim = float(compute_semantic_similarity_batch(vectorizer, [resume_text], [job_text])[0])
    else:
        sem_sim = _ad_hoc_tfidf_similarity(resume_text, job_text)

    features = extract_pair_features(
        resume_text=resume_text,
        job_text=job_text,
        semantic_similarity=sem_sim,
        resume_skills=resume_skills,
        job_required_skills=job_required_skills,
        job_preferred_skills=job_preferred_skills,
    )
    skill_cmp = features.pop("skill_comparison")

    if bundle is not None and bundle.get("production_method") == "random_forest":
        vec_row = np.asarray([[float(features[col]) for col in FEATURE_COLUMNS]], dtype=np.float64)
        rf_pred = float(np.clip(bundle["random_forest"].predict(vec_row)[0], 0.0, 100.0))
        score = round(rf_pred, 2)
        scoring_method = "random_forest"
        model_version = str(bundle.get("model_version") or "ats-rf-v1.0.0")
        notes = metadata.get("selection_reason") or "Predicted by resume-grouped RandomForestRegressor."
    else:
        weights = (bundle or {}).get("transparent_weights") or DEFAULT_WEIGHTS
        score = _weighted_baseline_score(features, weights)
        scoring_method = "transparent_baseline"
        model_version = str((bundle or {}).get("model_version") or "baseline-v1.0.0")
        notes = metadata.get("selection_reason") or (
            "Computed via transparent weighted baseline over skill coverage, TF-IDF semantic similarity, "
            "project relevance, resume structure, education, and experience alignment."
        )

    recommendations = _generate_recommendations(features, skill_cmp)

    return {
        "compatibility_score": score,
        "scoring_method": scoring_method,
        "model_version": model_version,
        "semantic_similarity": features["semantic_similarity"],
        "skill_match_percent": features["skill_match_percent"],
        "project_relevance": features["project_relevance"],
        "structure_score": features["structure_score"],
        "education_alignment": features["education_alignment"],
        "experience_alignment": features["experience_alignment"],
        "matched_skills": skill_cmp["matched"],
        "partial_skills": skill_cmp["partial"],
        "missing_skills": skill_cmp["missing"],
        "gap_items": skill_cmp["gap_items"],
        "recommendations": recommendations,
        "notes": notes,
    }
