from __future__ import annotations

import json
import logging
import re

from google import genai
from google.genai import types

from core.config import settings

logger = logging.getLogger(__name__)

RUBRIC_WEIGHTS = {
    "technical_accuracy": 0.25,
    "relevance": 0.20,
    "completeness": 0.20,
    "communication_clarity": 0.15,
    "problem_solving": 0.20,
}


def is_gemini_configured() -> bool:
    return bool(settings.gemini_api_key.strip())


def _fallback_initial_questions(
    interview_type: str,
    role_title: str,
    skills: list[str],
    projects: list[str],
    required_skills: list[str],
) -> list[dict]:
    top_skill = (required_skills or skills or ["Python"])[0]
    second_skill = (required_skills or skills or ["SQL", "APIs"])[min(1, len(required_skills or skills or ["SQL", "APIs"]) - 1)]
    proj_hint = projects[0][:100] if projects else "your primary technical project"

    if interview_type == "hr":
        return [
            {
                "category": "hr",
                "prompt": f"Tell me about yourself and why you are interested in the {role_title} position.",
                "source": "structured_fallback",
            },
            {
                "category": "hr",
                "prompt": "Describe a situation where you faced a tight deadline or team disagreement. What actions did you take and what was the outcome?",
                "source": "structured_fallback",
            },
            {
                "category": "hr",
                "prompt": "Tell me about a mistake or bug you caught late in a project. What did you learn and how did you prevent it afterward?",
                "source": "structured_fallback",
            },
        ]

    if interview_type == "resume":
        return [
            {
                "category": "resume",
                "prompt": f"Walk me through {proj_hint}. What problem were you solving, and what was your specific contribution?",
                "source": "structured_fallback",
            },
            {
                "category": "resume",
                "prompt": f"On your resume you list {top_skill}. Describe a challenging technical decision or tradeoff you made using {top_skill}.",
                "source": "structured_fallback",
            },
            {
                "category": "resume",
                "prompt": "If you had two more weeks to improve that project for production traffic, what would you refactor or test first?",
                "source": "structured_fallback",
            },
        ]

    if interview_type == "job_specific":
        return [
            {
                "category": "job_specific",
                "prompt": f"For the {role_title} role, how would you design a reliable workflow using {top_skill} and {second_skill}?",
                "source": "structured_fallback",
            },
            {
                "category": "job_specific",
                "prompt": f"How do you validate edge cases, error handling, and performance when working with {top_skill}?",
                "source": "structured_fallback",
            },
            {
                "category": "job_specific",
                "prompt": f"Tell me how your existing experience prepares you for the core responsibilities of {role_title}, and how you would ramp up on unfamiliar tools.",
                "source": "structured_fallback",
            },
        ]

    # Default: technical
    return [
        {
            "category": "technical",
            "prompt": f"Explain the core principles of {top_skill} and a common performance or correctness pitfall you watch out for.",
            "source": "structured_fallback",
        },
        {
            "category": "technical",
            "prompt": f"Suppose an API or query backed by {second_skill} becomes slow under load. Walk me through how you would diagnose and fix it step by step.",
            "source": "structured_fallback",
        },
        {
            "category": "technical",
            "prompt": "Compare two approaches to structuring data or state in a service you built, and explain the time/space or maintainability tradeoffs.",
            "source": "structured_fallback",
        },
    ]


def generate_initial_questions(
    interview_type: str,
    role_title: str,
    skills: list[str],
    projects: list[str],
    required_skills: list[str],
) -> list[dict]:
    if not is_gemini_configured():
        return _fallback_initial_questions(interview_type, role_title, skills, projects, required_skills)

    prompt = (
        f"You are an experienced technical/placement interviewer.\n"
        f"Generate 3 crisp, realistic {interview_type} interview questions for a student applying for '{role_title}'.\n"
        f"Candidate skills: {skills[:10]}\n"
        f"Candidate projects: {projects[:3]}\n"
        f"Role required skills: {required_skills[:10]}\n\n"
        'Return strict JSON: {"questions": [{"category": str, "prompt": str}]}.'
    )
    try:
        client = genai.Client(api_key=settings.gemini_api_key.strip())
        resp = client.models.generate_content(
            model=settings.gemini_fast_model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        data = json.loads(resp.text or "{}")
        items = data.get("questions") or []
        if not items:
            return _fallback_initial_questions(interview_type, role_title, skills, projects, required_skills)
        return [
            {
                "category": str(q.get("category") or interview_type)[:32],
                "prompt": str(q.get("prompt") or "").strip(),
                "source": "gemini",
            }
            for q in items[:4]
            if str(q.get("prompt") or "").strip()
        ]
    except Exception as exc:
        logger.warning("Gemini question generation failed (%s), falling back", type(exc).__name__)
        return _fallback_initial_questions(interview_type, role_title, skills, projects, required_skills)


def generate_followup_question(
    interview_type: str,
    question_prompt: str,
    answer_text: str,
    role_title: str,
) -> tuple[str, str]:
    """Generate one contextual follow-up prompt based on the candidate's latest answer."""
    if not is_gemini_configured():
        words = answer_text.strip().split()
        if len(words) < 25:
            return (
                "Can you expand on that with a concrete example, the exact steps you took, and a measurable outcome?",
                "structured_fallback",
            )
        return (
            f"Following up on your answer for the {role_title} role: what edge case or failure mode would you test first, and why?",
            "structured_fallback",
        )

    prompt = (
        f"Interview type: {interview_type} | Role: {role_title}\n"
        f"Question asked: {question_prompt}\n"
        f"Candidate answer: {answer_text}\n\n"
        'Ask ONE concise, natural follow-up question probing depth, edge cases, or clarity. Return JSON: {"prompt": str}.'
    )
    try:
        client = genai.Client(api_key=settings.gemini_api_key.strip())
        resp = client.models.generate_content(
            model=settings.gemini_fast_model,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        data = json.loads(resp.text or "{}")
        text = str(data.get("prompt") or "").strip()
        if text:
            return text, "gemini"
    except Exception as exc:
        logger.warning("Gemini follow-up failed (%s), falling back", type(exc).__name__)
    return (
        "What tradeoff or failure scenario did you consider there, and how would you verify your solution?",
        "structured_fallback",
    )


def _deterministic_evaluate_pair(question_prompt: str, answer_text: str, target_skills: list[str]) -> dict:
    text = answer_text.strip()
    words = re.findall(r"\b\w+\b", text.lower())
    word_count = len(words)

    if word_count == 0:
        return {
            "technical_accuracy": 0.0,
            "relevance": 0.0,
            "completeness": 0.0,
            "communication_clarity": 0.0,
            "problem_solving": 0.0,
            "comments": "No answer was recorded for this question.",
            "strengths": [],
            "weaknesses": ["Question left unanswered."],
            "suggestions": ["Provide a structured answer with context, actions taken, and technical reasoning."],
        }

    q_tokens = set(re.findall(r"[a-z]{4,}", question_prompt.lower()))
    a_tokens = set(words)
    overlap_ratio = len(q_tokens & a_tokens) / max(1, min(len(q_tokens), 10))

    skill_hits = sum(1 for s in target_skills if s.lower() in text.lower())
    reasoning_markers = {"because", "tradeoff", "therefore", "however", "latency", "complexity", "test", "edge", "metric", "result", "error", "index", "cache"}
    star_markers = {"situation", "task", "action", "result", "built", "implemented", "measured", "improved", "reduced"}
    reasoning_hits = len(a_tokens & reasoning_markers)
    star_hits = len(a_tokens & star_markers)

    # Length factor (sweet spot 35-140 words)
    depth_score = min(100.0, (word_count / 65.0) * 75.0 + 15.0) if word_count >= 8 else word_count * 4.0

    technical_accuracy = round(min(96.0, max(20.0, 42.0 + skill_hits * 12.0 + reasoning_hits * 7.0 + depth_score * 0.2)), 2)
    relevance = round(min(96.0, max(25.0, 45.0 + overlap_ratio * 38.0 + min(15.0, word_count * 0.4))), 2)
    completeness = round(min(95.0, max(18.0, depth_score * 0.78 + star_hits * 5.0)), 2)
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    avg_sentence_len = word_count / max(1, len(sentences))
    clarity_penalty = 10.0 if avg_sentence_len > 42 else 0.0
    communication_clarity = round(min(95.0, max(30.0, 55.0 + min(25.0, len(sentences) * 6.0) + (12.0 if word_count >= 25 else 0.0) - clarity_penalty)), 2)
    problem_solving = round(min(96.0, max(20.0, 38.0 + reasoning_hits * 9.0 + star_hits * 6.0 + depth_score * 0.2)), 2)

    strengths: list[str] = []
    weaknesses: list[str] = []
    suggestions: list[str] = []

    if relevance >= 70:
        strengths.append("Directly addressed the core topic of the prompt.")
    else:
        weaknesses.append("Answer stayed loosely connected to key terms in the question.")
        suggestions.append("Restate the core requirement upfront before diving into details.")

    if reasoning_hits >= 2:
        strengths.append("Included engineering tradeoffs, failure cases, or causal reasoning.")
    else:
        weaknesses.append("Limited discussion of tradeoffs, constraints, or edge cases.")
        suggestions.append("Explain why you chose your approach over an alternative and mention one failure mode.")

    if word_count < 30:
        weaknesses.append("Response was brief and omitted concrete implementation details.")
        suggestions.append("Aim for 60-120 words using the STAR structure (Context, Action, Tradeoff, Measurable Result).")
    else:
        strengths.append("Provided sufficient detail to follow your thought process.")

    return {
        "technical_accuracy": technical_accuracy,
        "relevance": relevance,
        "completeness": completeness,
        "communication_clarity": communication_clarity,
        "problem_solving": problem_solving,
        "comments": (
            f"Evaluated {word_count}-word response across 5 rubric dimensions "
            f"(deterministic rubric evaluator; configure GEMINI_API_KEY for AI semantic critique)."
        ),
        "strengths": strengths,
        "weaknesses": weaknesses,
        "suggestions": suggestions,
    }


def evaluate_interview_qa(
    interview_type: str,
    role_title: str,
    qa_pairs: list[dict],
    target_skills: list[str],
) -> dict:
    """Evaluate all Q&A pairs and return per-question feedback plus overall rubric summary."""
    if not qa_pairs:
        return {
            "overall_score": 0.0,
            "per_question": [],
            "overall_feedback": {
                "technical_accuracy": 0.0,
                "relevance": 0.0,
                "completeness": 0.0,
                "communication_clarity": 0.0,
                "problem_solving": 0.0,
                "comments": "No answers were submitted in this session.",
                "strengths": [],
                "weaknesses": ["No interview answers submitted."],
                "suggestions": ["Answer at least one question before ending evaluation."],
            },
        }

    if is_gemini_configured():
        prompt = (
            f"Evaluate this {interview_type} mock interview for the role '{role_title}'.\n"
            f"Target skills: {target_skills[:10]}\n"
            f"Q&A pairs: {json.dumps(qa_pairs)}\n\n"
            "Score each answer from 0-100 on: technical_accuracy, relevance, completeness, "
            "communication_clarity, problem_solving.\n"
            "Return strict JSON:\n"
            '{"per_question": [{"question_id": str, "technical_accuracy": float, "relevance": float, '
            '"completeness": float, "communication_clarity": float, "problem_solving": float, '
            '"comments": str, "strengths": [str], "weaknesses": [str], "suggestions": [str]}], '
            '"overall_summary": {"comments": str, "strengths": [str], "weaknesses": [str], "suggestions": [str]}}'
        )
        try:
            client = genai.Client(api_key=settings.gemini_api_key.strip())
            resp = client.models.generate_content(
                model=settings.gemini_text_model,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json"),
            )
            data = json.loads(resp.text or "{}")
            pq = data.get("per_question") or []
            if pq:
                avgs = {}
                for k in RUBRIC_WEIGHTS:
                    vals = [float(item.get(k, 60.0)) for item in pq]
                    avgs[k] = round(max(0.0, min(100.0, sum(vals) / len(vals))), 2)
                overall_score = round(sum(avgs[k] * w for k, w in RUBRIC_WEIGHTS.items()), 2)
                summary = data.get("overall_summary") or {}
                return {
                    "overall_score": overall_score,
                    "per_question": pq,
                    "overall_feedback": {
                        **avgs,
                        "comments": str(summary.get("comments") or "Evaluated by Gemini AI interviewer."),
                        "strengths": list(summary.get("strengths") or []),
                        "weaknesses": list(summary.get("weaknesses") or []),
                        "suggestions": list(summary.get("suggestions") or []),
                    },
                }
        except Exception as exc:
            logger.warning("Gemini evaluation failed (%s), falling back to deterministic rubric", type(exc).__name__)

    per_question = []
    for pair in qa_pairs:
        ev = _deterministic_evaluate_pair(pair["prompt"], pair["answer"], target_skills)
        ev["question_id"] = pair["question_id"]
        per_question.append(ev)

    avgs = {}
    for k in RUBRIC_WEIGHTS:
        avgs[k] = round(sum(item[k] for item in per_question) / len(per_question), 2)
    overall_score = round(sum(avgs[k] * w for k, w in RUBRIC_WEIGHTS.items()), 2)

    all_strengths = list(dict.fromkeys(s for item in per_question for s in item["strengths"]))[:4]
    all_weaknesses = list(dict.fromkeys(w for item in per_question for w in item["weaknesses"]))[:4]
    all_suggestions = list(dict.fromkeys(sg for item in per_question for sg in item["suggestions"]))[:4]

    return {
        "overall_score": overall_score,
        "per_question": per_question,
        "overall_feedback": {
            **avgs,
            "comments": f"Overall rubric score {overall_score}/100 across {len(per_question)} answered question(s).",
            "strengths": all_strengths,
            "weaknesses": all_weaknesses,
            "suggestions": all_suggestions,
        },
    }
