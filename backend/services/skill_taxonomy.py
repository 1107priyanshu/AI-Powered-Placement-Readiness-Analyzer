from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
CATALOG_DIR = BACKEND_DIR / "ml" / "catalog"
TAXONOMY_PATH = CATALOG_DIR / "skill_taxonomy.json"
ROLES_PATH = CATALOG_DIR / "job_roles_catalog.json"

# Canonical skill -> {category, display, aliases}
CURATED_SKILLS: dict[str, dict] = {
    "python": {"display": "Python", "category": "programming", "aliases": ["py", "python3", "python 3"]},
    "java": {"display": "Java", "category": "programming", "aliases": ["core java", "java 8", "java 17"]},
    "javascript": {"display": "JavaScript", "category": "programming", "aliases": ["js", "ecmascript", "es6"]},
    "typescript": {"display": "TypeScript", "category": "programming", "aliases": ["ts"]},
    "c++": {"display": "C++", "category": "programming", "aliases": ["cpp"]},
    "c#": {"display": "C#", "category": "programming", "aliases": ["csharp", "c sharp"]},
    "go": {"display": "Go", "category": "programming", "aliases": ["golang"]},
    "rust": {"display": "Rust", "category": "programming", "aliases": []},
    "sql": {"display": "SQL", "category": "databases", "aliases": ["structured query language", "tsql", "pl/sql"]},
    "postgresql": {"display": "PostgreSQL", "category": "databases", "aliases": ["postgres", "psql", "pgvector"]},
    "mysql": {"display": "MySQL", "category": "databases", "aliases": []},
    "mongodb": {"display": "MongoDB", "category": "databases", "aliases": ["mongo"]},
    "redis": {"display": "Redis", "category": "databases", "aliases": []},
    "react": {"display": "React", "category": "frontend", "aliases": ["reactjs", "react.js"]},
    "next.js": {"display": "Next.js", "category": "frontend", "aliases": ["nextjs"]},
    "angular": {"display": "Angular", "category": "frontend", "aliases": ["angularjs"]},
    "vue.js": {"display": "Vue.js", "category": "frontend", "aliases": ["vuejs", "vue"]},
    "html": {"display": "HTML", "category": "frontend", "aliases": ["html5"]},
    "css": {"display": "CSS", "category": "frontend", "aliases": ["css3"]},
    "tailwind css": {"display": "Tailwind CSS", "category": "frontend", "aliases": ["tailwindcss", "tailwind"]},
    "node.js": {"display": "Node.js", "category": "backend", "aliases": ["nodejs", "node"]},
    "express": {"display": "Express.js", "category": "backend", "aliases": ["expressjs", "express.js"]},
    "fastapi": {"display": "FastAPI", "category": "backend", "aliases": []},
    "django": {"display": "Django", "category": "backend", "aliases": []},
    "flask": {"display": "Flask", "category": "backend", "aliases": []},
    "spring boot": {"display": "Spring Boot", "category": "backend", "aliases": ["spring", "spring mvc"]},
    "rest api": {"display": "REST API", "category": "backend", "aliases": ["restful", "restful api", "rest apis", "web api"]},
    "graphql": {"display": "GraphQL", "category": "backend", "aliases": []},
    "microservices": {"display": "Microservices", "category": "architecture", "aliases": ["microservice architecture"]},
    "system design": {"display": "System Design", "category": "architecture", "aliases": ["distributed systems", "scalable systems"]},
    "data structures and algorithms": {
        "display": "Data Structures & Algorithms",
        "category": "cs_fundamentals",
        "aliases": ["dsa", "data structures", "algorithms"],
    },
    "object oriented programming": {
        "display": "Object-Oriented Programming",
        "category": "cs_fundamentals",
        "aliases": ["oop", "oops", "object-oriented programming"],
    },
    "docker": {"display": "Docker", "category": "devops", "aliases": ["containerization", "containers"]},
    "kubernetes": {"display": "Kubernetes", "category": "devops", "aliases": ["k8s"]},
    "aws": {"display": "AWS", "category": "cloud", "aliases": ["amazon web services", "ec2", "s3", "lambda"]},
    "azure": {"display": "Microsoft Azure", "category": "cloud", "aliases": ["microsoft azure"]},
    "gcp": {"display": "Google Cloud Platform", "category": "cloud", "aliases": ["google cloud"]},
    "ci/cd": {"display": "CI/CD", "category": "devops", "aliases": ["github actions", "jenkins", "gitlab ci"]},
    "git": {"display": "Git", "category": "tools", "aliases": ["github", "gitlab", "version control"]},
    "linux": {"display": "Linux", "category": "tools", "aliases": ["unix", "bash", "shell scripting"]},
    "machine learning": {"display": "Machine Learning", "category": "ml_ai", "aliases": ["ml"]},
    "deep learning": {"display": "Deep Learning", "category": "ml_ai", "aliases": ["dl", "neural networks"]},
    "natural language processing": {"display": "NLP", "category": "ml_ai", "aliases": ["nlp"]},
    "computer vision": {"display": "Computer Vision", "category": "ml_ai", "aliases": ["opencv", "cv"]},
    "scikit-learn": {"display": "Scikit-learn", "category": "ml_ai", "aliases": ["sklearn", "scikit learn"]},
    "pandas": {"display": "Pandas", "category": "data", "aliases": []},
    "numpy": {"display": "NumPy", "category": "data", "aliases": []},
    "tensorflow": {"display": "TensorFlow", "category": "ml_ai", "aliases": ["tf"]},
    "pytorch": {"display": "PyTorch", "category": "ml_ai", "aliases": ["torch"]},
    "power bi": {"display": "Power BI", "category": "analytics", "aliases": ["powerbi"]},
    "tableau": {"display": "Tableau", "category": "analytics", "aliases": []},
    "excel": {"display": "Excel", "category": "analytics", "aliases": ["microsoft excel", "ms excel"]},
    "statistics": {"display": "Statistics", "category": "data", "aliases": ["statistical analysis", "probability"]},
    "data analysis": {"display": "Data Analysis", "category": "analytics", "aliases": ["data analytics", "exploratory data analysis", "eda"]},
    "testing": {"display": "Software Testing", "category": "quality", "aliases": ["unit testing", "pytest", "jest", "automated testing"]},
    "agile": {"display": "Agile / Scrum", "category": "methodology", "aliases": ["scrum", "kanban"]},
    "communication": {"display": "Communication", "category": "soft_skills", "aliases": ["technical communication", "stakeholder management"]},
    "problem solving": {"display": "Problem Solving", "category": "soft_skills", "aliases": ["analytical thinking", "critical thinking"]},
    "project management": {"display": "Project Management", "category": "business", "aliases": []},
    "financial analysis": {"display": "Financial Analysis", "category": "finance", "aliases": ["financial modeling", "valuation"]},
    "accounting": {"display": "Accounting", "category": "finance", "aliases": ["gaap", "bookkeeping"]},
    "crm": {"display": "CRM", "category": "business", "aliases": ["salesforce", "hubspot"]},
}

# Skills that count as partial match when the candidate has a related skill in the same cluster
RELATED_SKILL_CLUSTERS: list[set[str]] = [
    {"sql", "postgresql", "mysql", "mongodb", "redis"},
    {"react", "next.js", "angular", "vue.js", "typescript", "javascript"},
    {"html", "css", "tailwind css"},
    {"fastapi", "django", "flask", "node.js", "express", "spring boot", "rest api", "graphql"},
    {"docker", "kubernetes", "ci/cd", "linux"},
    {"aws", "azure", "gcp"},
    {"machine learning", "deep learning", "scikit-learn", "tensorflow", "pytorch", "natural language processing", "computer vision"},
    {"pandas", "numpy", "data analysis", "statistics", "power bi", "tableau", "excel"},
    {"system design", "microservices", "data structures and algorithms"},
]


@lru_cache(maxsize=1)
def load_taxonomy() -> tuple[dict[str, dict], dict[str, str]]:
    """Return (canonical_map, alias_to_canonical_map)."""
    canonical: dict[str, dict] = {k: dict(v) for k, v in CURATED_SKILLS.items()}
    if TAXONOMY_PATH.exists():
        try:
            raw = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
            for item in raw.get("skills", []):
                name = str(item.get("name", "")).strip().lower()
                if not name or len(name) < 2:
                    continue
                if name not in canonical:
                    canonical[name] = {
                        "display": item.get("display_name") or name.title(),
                        "category": item.get("category") or "general",
                        "aliases": item.get("aliases") or [],
                    }
        except (OSError, ValueError):
            pass

    alias_map: dict[str, str] = {}
    for canon, meta in canonical.items():
        alias_map[canon] = canon
        for alias in meta.get("aliases", []):
            a = str(alias).strip().lower()
            if a:
                alias_map[a] = canon
    return canonical, alias_map


def normalize_skill(raw: str) -> str:
    """Normalize a skill string to its canonical lowercase name."""
    cleaned = re.sub(r"\s+", " ", raw.strip().lower())
    _, alias_map = load_taxonomy()
    return alias_map.get(cleaned, cleaned)


def display_skill(canonical_name: str) -> str:
    canonical, _ = load_taxonomy()
    meta = canonical.get(canonical_name.lower())
    if meta:
        return meta["display"]
    return canonical_name.title() if canonical_name.islower() else canonical_name


@lru_cache(maxsize=1)
def _compiled_skill_regex() -> tuple[re.Pattern[str], dict[str, str]]:
    _, alias_map = load_taxonomy()
    # Sort longer aliases first so "next.js" matches before "js"
    terms = [t for t in sorted(alias_map.keys(), key=len, reverse=True) if len(t) >= 2]
    alternation = "|".join(re.escape(t) for t in terms)
    pattern = re.compile(rf"(?<!\w)({alternation})(?!\w)", re.IGNORECASE)
    return pattern, alias_map


def extract_skills_from_text(text: str) -> list[str]:
    """Extract sorted unique canonical skill names present in text."""
    if not text or not text.strip():
        return []
    pattern, alias_map = _compiled_skill_regex()
    found: set[str] = set()
    for match in pattern.finditer(text):
        canon = alias_map.get(match.group(1).lower())
        if canon:
            found.add(canon)
    return sorted(found)


def _related_skills_for(skill: str) -> set[str]:
    related: set[str] = set()
    for cluster in RELATED_SKILL_CLUSTERS:
        if skill in cluster:
            related |= cluster
    related.discard(skill)
    return related


def compare_skills(
    resume_skills: list[str],
    required_skills: list[str],
    preferred_skills: list[str] | None = None,
    resume_text: str = "",
) -> dict:
    """Compare normalized resume skills against job required and preferred skills."""
    res_set = {normalize_skill(s) for s in resume_skills if s.strip()}
    if resume_text:
        res_set |= set(extract_skills_from_text(resume_text))

    req_list = list(dict.fromkeys(normalize_skill(s) for s in required_skills if s.strip()))
    pref_list = list(
        dict.fromkeys(
            normalize_skill(s)
            for s in (preferred_skills or [])
            if s.strip() and normalize_skill(s) not in req_list
        )
    )

    matched: list[str] = []
    partial: list[str] = []
    missing: list[str] = []
    gap_items: list[dict] = []

    def evaluate_target(skill: str, is_required: bool) -> None:
        if skill in res_set:
            matched.append(skill)
            gap_items.append(
                {
                    "skill_name": display_skill(skill),
                    "canonical": skill,
                    "status": "matched",
                    "priority": "keep",
                    "resume_evidence": f"Found {display_skill(skill)} in resume",
                    "job_requirement": "Required" if is_required else "Preferred",
                }
            )
            return

        related_found = sorted(res_set & _related_skills_for(skill))
        if related_found:
            partial.append(skill)
            rel_display = ", ".join(display_skill(r) for r in related_found[:3])
            gap_items.append(
                {
                    "skill_name": display_skill(skill),
                    "canonical": skill,
                    "status": "partial",
                    "priority": "medium" if is_required else "low",
                    "resume_evidence": f"Related skill(s) present: {rel_display}",
                    "job_requirement": "Required" if is_required else "Preferred",
                }
            )
            return

        missing.append(skill)
        gap_items.append(
            {
                "skill_name": display_skill(skill),
                "canonical": skill,
                "status": "missing",
                "priority": "high" if is_required else "medium",
                "resume_evidence": "Not detected in resume",
                "job_requirement": "Required" if is_required else "Preferred",
            }
        )

    for skill in req_list:
        evaluate_target(skill, True)
    for skill in pref_list:
        evaluate_target(skill, False)

    total_targets = len(req_list) + len(pref_list)
    if total_targets == 0:
        skill_match_percent = 100.0 if res_set else 0.0
        required_coverage = 100.0 if res_set else 0.0
    else:
        weighted_hits = len(matched) + 0.5 * len(partial)
        skill_match_percent = round(min(100.0, (weighted_hits / total_targets) * 100.0), 2)
        if req_list:
            req_hits = sum(1.0 for s in req_list if s in matched) + sum(0.5 for s in req_list if s in partial)
            required_coverage = round(min(100.0, (req_hits / len(req_list)) * 100.0), 2)
        else:
            required_coverage = skill_match_percent

    return {
        "resume_skills": sorted(display_skill(s) for s in res_set),
        "matched": [display_skill(s) for s in matched],
        "partial": [display_skill(s) for s in partial],
        "missing": [display_skill(s) for s in missing],
        "skill_match_percent": skill_match_percent,
        "required_coverage": required_coverage,
        "gap_items": gap_items,
    }
