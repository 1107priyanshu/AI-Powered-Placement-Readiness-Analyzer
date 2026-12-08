from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from core.config import ROOT_DIR  # noqa: E402
from database.session import SessionLocal  # noqa: E402
from models.skill import Skill  # noqa: E402
from services.skill_taxonomy import (  # noqa: E402
    CATALOG_DIR,
    CURATED_SKILLS,
    ROLES_PATH,
    TAXONOMY_PATH,
    display_skill,
    normalize_skill,
)

DATASETS_DIR = ROOT_DIR / "datasets"


def build_catalog_from_dataset_b(max_skills: int = 250, max_roles: int = 24) -> tuple[Path, Path]:
    """Extract skill taxonomy and predefined job roles from Dataset B without loading 768-d embeddings."""
    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    job_csv = DATASETS_DIR / "job.csv"
    cv_csv = DATASETS_DIR / "cv.csv"

    skill_counts: Counter[str] = Counter()
    skill_categories: dict[str, str] = {}

    if job_csv.exists():
        job_df = pd.read_csv(
            job_csv,
            usecols=["job_id", "job_title", "category", "job_description", "clean_skills_json", "education_text", "years_required"],
        )
        for _, row in job_df.iterrows():
            try:
                skills_list = json.loads(row["clean_skills_json"])
            except Exception:
                continue
            cat = str(row.get("category") or "general").strip()
            for raw_skill in skills_list:
                norm = normalize_skill(str(raw_skill))
                if 2 <= len(norm) <= 45 and not norm.replace(".", "").isdigit():
                    skill_counts[norm] += 2
                    skill_categories.setdefault(norm, cat.lower())
    else:
        job_df = pd.DataFrame()

    if cv_csv.exists():
        for chunk in pd.read_csv(cv_csv, usecols=["clean_skills_json"], chunksize=2500):
            for raw_json in chunk["clean_skills_json"].dropna():
                try:
                    skills_list = json.loads(raw_json)
                except Exception:
                    continue
                if not skills_list:
                    continue
                for raw_skill in skills_list:
                    norm = normalize_skill(str(raw_skill))
                    if 2 <= len(norm) <= 45 and not norm.replace(".", "").isdigit():
                        skill_counts[norm] += 1

    # Merge curated taxonomy + top Dataset B skills
    taxonomy_items: list[dict] = []
    seen: set[str] = set()
    for canon, meta in CURATED_SKILLS.items():
        seen.add(canon)
        taxonomy_items.append(
            {
                "name": canon,
                "display_name": meta["display"],
                "category": meta["category"],
                "aliases": meta["aliases"],
                "dataset_b_count": skill_counts.get(canon, 0),
            }
        )

    for skill, count in skill_counts.most_common(max_skills * 2):
        if skill in seen:
            continue
        # Keep concise multi-word technical phrases only
        if len(skill.split()) > 4 or count < 15:
            continue
        seen.add(skill)
        taxonomy_items.append(
            {
                "name": skill,
                "display_name": display_skill(skill),
                "category": skill_categories.get(skill, "general"),
                "aliases": [],
                "dataset_b_count": count,
            }
        )
        if len(taxonomy_items) >= len(CURATED_SKILLS) + max_skills:
            break

    TAXONOMY_PATH.write_text(
        json.dumps(
            {
                "source": "curated_plus_dataset_b",
                "note": "Seeded from Dataset B clean_skills_json (empty lists excluded). Not a human-annotated benchmark.",
                "skills": taxonomy_items,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    roles: list[dict] = []
    seen_titles: set[str] = set()
    if not job_df.empty:
        # Pick representative clean job descriptions across categories
        for _, row in job_df.iterrows():
            title = str(row.get("job_title") or "").strip()
            desc = str(row.get("job_description") or "").strip()
            if not title or len(title) > 80 or len(desc) < 200:
                continue
            title_key = title.lower()
            if title_key in seen_titles:
                continue
            try:
                skills_raw = json.loads(row["clean_skills_json"])
            except Exception:
                skills_raw = []
            if len(skills_raw) < 3:
                continue

            req_skills = list(dict.fromkeys(display_skill(normalize_skill(s)) for s in skills_raw[:10] if str(s).strip()))
            yrs = row.get("years_required")
            try:
                yrs_num = float(yrs)
                # Cap years_required at 15 per dataset inspection report
                capped_yrs = min(15.0, max(0.0, yrs_num))
                exp_req = f"0-{int(capped_yrs)} years (capped from dataset catalog)" if capped_yrs > 0 else "Entry-level / Fresher"
            except Exception:
                exp_req = None

            seen_titles.add(title_key)
            roles.append(
                {
                    "title": title,
                    "category": str(row.get("category") or "GENERAL"),
                    "sample_description": desc[:2500],
                    "required_skills": req_skills,
                    "education_requirements": str(row.get("education_text") or "").strip()[:300] or None,
                    "experience_requirements": exp_req,
                }
            )
            if len(roles) >= max_roles:
                break

    ROLES_PATH.write_text(
        json.dumps(
            {
                "source": "dataset_b_job_csv",
                "note": "Seeded from datasets/job.csv with years_required capped at 15.",
                "roles": roles,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return TAXONOMY_PATH, ROLES_PATH


def seed_skills_in_db(db: Session) -> int:
    """Idempotently upsert taxonomy skills into PostgreSQL skills table."""
    if not TAXONOMY_PATH.exists():
        build_catalog_from_dataset_b()
    data = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
    existing = {s.name: s for s in db.scalars(select(Skill)).all()}
    inserted = 0
    for item in data.get("skills", []):
        name = item["name"]
        if name not in existing:
            db.add(
                Skill(
                    name=name,
                    display_name=item["display_name"],
                    category=item.get("category"),
                    aliases=item.get("aliases") or [],
                )
            )
            inserted += 1
    db.commit()
    return inserted


if __name__ == "__main__":
    tax_path, roles_path = build_catalog_from_dataset_b()
    print(f"Wrote {tax_path} and {roles_path}")
    with SessionLocal() as session:
        added = seed_skills_in_db(session)
        print(f"Seeded {added} new skills into PostgreSQL.")
