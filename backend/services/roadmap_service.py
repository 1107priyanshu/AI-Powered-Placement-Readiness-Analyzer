from __future__ import annotations

import json
import logging

from google import genai
from google.genai import types

from core.config import settings

logger = logging.getLogger(__name__)


def _fallback_roadmap(
    role_title: str,
    missing_skills: list[str],
    partial_skills: list[str],
    focus: str | None,
    weeks: int,
) -> dict:
    targets = list(missing_skills) + list(partial_skills)
    if not targets:
        targets = [focus or "System Design", "Data Structures & Algorithms", "SQL Optimization", "Mock Interviews"]

    tasks: list[dict] = []
    order = 0
    for week in range(1, weeks + 1):
        skill_a = targets[(week - 1) % len(targets)]
        skill_b = targets[(week) % len(targets)] if len(targets) > 1 else skill_a
        priority = "high" if skill_a in missing_skills or week <= 2 else "medium"

        week_items = [
            {
                "week_number": week,
                "title": f"Study {skill_a} fundamentals & architecture",
                "description": f"Review core concepts, idiomatic patterns, and interview-relevant internals for {skill_a}.",
                "task_type": "topic",
                "priority": priority,
                "estimated_hours": 3.5,
            },
            {
                "week_number": week,
                "title": f"Hands-on exercises in {skill_a}",
                "description": f"Complete 4-6 practical exercises applying {skill_a} to {role_title} scenarios.",
                "task_type": "exercise",
                "priority": priority,
                "estimated_hours": 3.0,
            },
            {
                "week_number": week,
                "title": f"Mini project: {skill_a} + {skill_b} deliverable",
                "description": f"Build and document a small, testable feature combining {skill_a} and {skill_b} for your portfolio.",
                "task_type": "project",
                "priority": "high" if week == 1 else "medium",
                "estimated_hours": 5.0,
            },
            {
                "week_number": week,
                "title": f"Practice interview questions on {skill_a}",
                "description": f"Answer 5 conceptual and debugging prompts on {skill_a} out loud using STAR or tradeoff framing.",
                "task_type": "question",
                "priority": "medium",
                "estimated_hours": 1.5,
            },
        ]
        for item in week_items:
            order += 1
            item["sort_order"] = order
            tasks.append(item)

    focus_label = focus or role_title
    return {
        "title": f"{weeks}-Week Placement Roadmap: {focus_label}",
        "summary": (
            f"Structured {weeks}-week plan prioritizing missing skills ({', '.join(missing_skills[:4]) or 'core depth'}) "
            f"and partial skills ({', '.join(partial_skills[:3]) or 'role alignment'}) for {role_title}."
        ),
        "generated_by": "structured_fallback",
        "tasks": tasks,
    }


def generate_learning_roadmap_plan(
    role_title: str,
    missing_skills: list[str],
    partial_skills: list[str],
    focus: str | None = None,
    weeks: int = 4,
) -> dict:
    """Generate a personalized learning roadmap using Gemini when configured, or structured fallback."""
    if not settings.gemini_api_key.strip():
        return _fallback_roadmap(role_title, missing_skills, partial_skills, focus, weeks)

    prompt = (
        f"Create a {weeks}-week placement preparation roadmap as JSON for a student targeting '{role_title}'.\n"
        f"Missing skills: {missing_skills or ['None specified']}\n"
        f"Partial skills: {partial_skills or ['None specified']}\n"
        f"Extra focus: {focus or 'General readiness'}\n\n"
        "Return strict JSON matching:\n"
        '{"title": str, "summary": str, "tasks": [{"week_number": int, "title": str, '
        '"description": str, "task_type": "topic"|"exercise"|"project"|"question", '
        '"priority": "high"|"medium"|"low", "estimated_hours": float}]}\n'
        f"Include 3-4 concrete tasks per week (weeks 1..{weeks})."
    )
    try:
        client = genai.Client(api_key=settings.gemini_api_key.strip())
        response = client.models.generate_content(
            model=settings.gemini_text_model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        data = json.loads(response.text or "{}")
        tasks = data.get("tasks") or []
        if not tasks:
            return _fallback_roadmap(role_title, missing_skills, partial_skills, focus, weeks)
        normalized_tasks = []
        for idx, t in enumerate(tasks, start=1):
            normalized_tasks.append(
                {
                    "week_number": max(1, min(weeks, int(t.get("week_number", 1)))),
                    "title": str(t.get("title", "Study task"))[:200],
                    "description": str(t.get("description", "")) or None,
                    "task_type": str(t.get("task_type", "topic"))[:32],
                    "priority": str(t.get("priority", "medium"))[:32],
                    "estimated_hours": float(t.get("estimated_hours", 2.0)),
                    "sort_order": idx,
                }
            )
        return {
            "title": str(data.get("title") or f"{weeks}-Week Roadmap: {role_title}")[:200],
            "summary": str(data.get("summary") or "") or None,
            "generated_by": "gemini",
            "tasks": normalized_tasks,
        }
    except Exception as exc:
        logger.warning("Gemini roadmap generation failed (%s), using structured fallback", type(exc).__name__)
        return _fallback_roadmap(role_title, missing_skills, partial_skills, focus, weeks)
