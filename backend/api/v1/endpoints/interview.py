from __future__ import annotations

import asyncio
import base64
import json
import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect, status
from google import genai
from google.genai import types
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import settings
from core.rate_limit import limiter
from core.security import decode_access_token, get_current_user
from database.session import SessionLocal, get_db
from models.interview import Interview, InterviewAnswer, InterviewFeedback, InterviewQuestion
from models.job import JobDescription
from models.resume import Resume, ResumeProfile
from models.skill import ResumeSkill, Skill
from models.user import User
from schemas.common import (
    InterviewAnswerRead,
    InterviewDetailResponse,
    InterviewFeedbackRead,
    InterviewQuestionRead,
    InterviewRead,
    InterviewSessionTurnResponse,
)
from schemas.requests import InterviewCreate, InterviewEvaluateRequest, InterviewSessionTurn
from services.activity_service import log_activity
from services.interview_service import (
    evaluate_interview_qa,
    generate_followup_question,
    generate_initial_questions,
    is_gemini_configured,
)
from services.readiness_service import recalculate_and_save_readiness

logger = logging.getLogger(__name__)

router = APIRouter(tags=["interview"])


def _load_detail(db: Session, interview: Interview) -> InterviewDetailResponse:
    questions = db.scalars(
        select(InterviewQuestion)
        .where(InterviewQuestion.interview_id == interview.id)
        .order_by(InterviewQuestion.order_index)
    ).all()
    q_ids = [q.id for q in questions]
    answers = (
        db.scalars(select(InterviewAnswer).where(InterviewAnswer.question_id.in_(q_ids)).order_by(InterviewAnswer.created_at)).all()
        if q_ids
        else []
    )
    feedback = db.scalars(
        select(InterviewFeedback).where(InterviewFeedback.interview_id == interview.id).order_by(InterviewFeedback.created_at)
    ).all()
    live_ws = f"/api/v1/interview/live/{interview.id}" if interview.mode == "voice" else None
    return InterviewDetailResponse(
        interview=InterviewRead.model_validate(interview),
        questions=[InterviewQuestionRead.model_validate(q) for q in questions],
        answers=[InterviewAnswerRead.model_validate(a) for a in answers],
        feedback=[InterviewFeedbackRead.model_validate(f) for f in feedback],
        gemini_configured=is_gemini_configured(),
        live_ws_url=live_ws,
    )


def _resolve_context(db: Session, user_id: uuid.UUID, job_id: uuid.UUID | None, resume_id: uuid.UUID | None) -> tuple[str, list[str], list[str], list[str]]:
    role_title = "Software Engineer"
    required_skills: list[str] = []
    if job_id is not None:
        job = db.get(JobDescription, job_id)
        if job is None or job.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
        role_title = job.title
        required_skills = list(job.required_skills or [])

    skills: list[str] = []
    projects: list[str] = []
    if resume_id is not None:
        resume = db.get(Resume, resume_id)
        if resume is None or resume.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        skills = list(
            db.scalars(
                select(Skill.display_name)
                .join(ResumeSkill, ResumeSkill.skill_id == Skill.id)
                .where(ResumeSkill.resume_id == resume.id)
            ).all()
        )
        profile = db.scalar(select(ResumeProfile).where(ResumeProfile.resume_id == resume.id))
        if profile and profile.projects:
            projects = [str(p) for p in profile.projects[:4]]
    return role_title, skills, projects, required_skills


@router.post("/interview/start", response_model=InterviewDetailResponse, status_code=status.HTTP_201_CREATED)
@router.post("/interviews", response_model=InterviewDetailResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@limiter.limit("20/minute")
def start_interview(
    request: Request,
    payload: InterviewCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewDetailResponse:
    role_title, skills, projects, required_skills = _resolve_context(
        db, current_user.id, payload.job_description_id, payload.resume_id
    )

    interview = Interview(
        user_id=current_user.id,
        job_description_id=payload.job_description_id,
        resume_id=payload.resume_id,
        interview_type=payload.interview_type,
        status="in_progress",
        mode=payload.mode,
        consent_audio=payload.consent_audio,
        started_at=datetime.now(timezone.utc),
    )
    db.add(interview)
    db.flush()

    questions = generate_initial_questions(
        interview_type=payload.interview_type,
        role_title=role_title,
        skills=skills,
        projects=projects,
        required_skills=required_skills,
    )
    for idx, q in enumerate(questions, start=1):
        db.add(
            InterviewQuestion(
                interview_id=interview.id,
                order_index=idx,
                category=q["category"],
                prompt=q["prompt"],
                source=q["source"],
            )
        )

    log_activity(
        db,
        current_user.id,
        "interview_started",
        f"Started {payload.mode} {payload.interview_type} mock interview for {role_title}",
        "interview",
        interview.id,
    )
    db.commit()
    db.refresh(interview)
    return _load_detail(db, interview)


@router.post("/interview/session", response_model=InterviewSessionTurnResponse)
@limiter.limit("60/minute")
def submit_interview_turn(
    request: Request,
    payload: InterviewSessionTurn,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewSessionTurnResponse:
    interview = db.get(Interview, payload.interview_id)
    if interview is None or interview.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")

    questions = db.scalars(
        select(InterviewQuestion)
        .where(InterviewQuestion.interview_id == interview.id)
        .order_by(InterviewQuestion.order_index)
    ).all()
    if not questions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Interview has no questions.")

    target_q = next((q for q in questions if q.id == payload.question_id), None) if payload.question_id else questions[-1]
    if target_q is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview question not found.")

    retain_audio = bool(payload.audio_retained and interview.consent_audio and interview.mode == "voice")
    answer = InterviewAnswer(
        question_id=target_q.id,
        transcript=payload.answer_text.strip(),
        audio_retained=retain_audio,
        duration_seconds=payload.duration_seconds,
    )
    db.add(answer)
    db.flush()

    followup_row: InterviewQuestion | None = None
    if payload.request_followup and len(questions) < 6:
        role_title = "Software Engineer"
        if interview.job_description_id:
            job = db.get(JobDescription, interview.job_description_id)
            if job:
                role_title = job.title
        followup_prompt, source = generate_followup_question(
            interview_type=interview.interview_type,
            question_prompt=target_q.prompt,
            answer_text=payload.answer_text,
            role_title=role_title,
        )
        followup_row = InterviewQuestion(
            interview_id=interview.id,
            order_index=len(questions) + 1,
            category=interview.interview_type,
            prompt=followup_prompt,
            source=source,
        )
        db.add(followup_row)
        db.flush()

    db.commit()
    db.refresh(answer)
    if followup_row is not None:
        db.refresh(followup_row)

    return InterviewSessionTurnResponse(
        answer=InterviewAnswerRead.model_validate(answer),
        followup_question=InterviewQuestionRead.model_validate(followup_row) if followup_row else None,
        completed=len(questions) >= 6,
    )


@router.post("/interview/evaluate", response_model=InterviewDetailResponse)
@limiter.limit("20/minute")
def evaluate_interview(
    request: Request,
    payload: InterviewEvaluateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewDetailResponse:
    interview = db.get(Interview, payload.interview_id)
    if interview is None or interview.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview session not found.")

    questions = db.scalars(
        select(InterviewQuestion)
        .where(InterviewQuestion.interview_id == interview.id)
        .order_by(InterviewQuestion.order_index)
    ).all()
    q_ids = [q.id for q in questions]
    answers = (
        db.scalars(select(InterviewAnswer).where(InterviewAnswer.question_id.in_(q_ids)).order_by(InterviewAnswer.created_at)).all()
        if q_ids
        else []
    )
    answer_by_qid: dict[uuid.UUID, str] = {}
    for ans in answers:
        prev = answer_by_qid.get(ans.question_id, "")
        answer_by_qid[ans.question_id] = (prev + "\n" + (ans.transcript or "")).strip()

    qa_pairs = [
        {"question_id": str(q.id), "prompt": q.prompt, "answer": answer_by_qid.get(q.id, "")}
        for q in questions
        if answer_by_qid.get(q.id, "").strip()
    ]

    role_title = "Software Engineer"
    target_skills: list[str] = []
    if interview.job_description_id:
        job = db.get(JobDescription, interview.job_description_id)
        if job:
            role_title = job.title
            target_skills = list(job.required_skills or [])

    eval_result = evaluate_interview_qa(interview.interview_type, role_title, qa_pairs, target_skills)

    # Clear prior feedback if re-evaluated
    old_fb = db.scalars(select(InterviewFeedback).where(InterviewFeedback.interview_id == interview.id)).all()
    for f in old_fb:
        db.delete(f)
    db.flush()

    for pq in eval_result["per_question"]:
        try:
            qid = uuid.UUID(str(pq["question_id"]))
        except ValueError:
            qid = None
        db.add(
            InterviewFeedback(
                interview_id=interview.id,
                question_id=qid,
                technical_accuracy=pq.get("technical_accuracy"),
                relevance=pq.get("relevance"),
                completeness=pq.get("completeness"),
                communication_clarity=pq.get("communication_clarity"),
                problem_solving=pq.get("problem_solving"),
                comments=pq.get("comments"),
                strengths=pq.get("strengths"),
                weaknesses=pq.get("weaknesses"),
                suggestions=pq.get("suggestions"),
            )
        )

    overall = eval_result["overall_feedback"]
    db.add(
        InterviewFeedback(
            interview_id=interview.id,
            question_id=None,
            technical_accuracy=overall.get("technical_accuracy"),
            relevance=overall.get("relevance"),
            completeness=overall.get("completeness"),
            communication_clarity=overall.get("communication_clarity"),
            problem_solving=overall.get("problem_solving"),
            comments=overall.get("comments"),
            strengths=overall.get("strengths"),
            weaknesses=overall.get("weaknesses"),
            suggestions=overall.get("suggestions"),
        )
    )

    interview.overall_score = eval_result["overall_score"]
    interview.status = "completed"
    interview.ended_at = datetime.now(timezone.utc)

    db.flush()
    recalculate_and_save_readiness(db, current_user.id, interview_id=interview.id)
    log_activity(
        db,
        current_user.id,
        "interview_evaluated",
        f"Completed {interview.interview_type} interview ({interview.overall_score}/100)",
        "interview",
        interview.id,
    )
    db.commit()
    db.refresh(interview)
    return _load_detail(db, interview)


@router.get("/interview/history", response_model=list[InterviewRead])
def interview_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[InterviewRead]:
    rows = db.scalars(
        select(Interview).where(Interview.user_id == current_user.id).order_by(Interview.created_at.desc())
    ).all()
    return [InterviewRead.model_validate(r) for r in rows]


@router.get("/interview/{interview_id}", response_model=InterviewDetailResponse)
def get_interview(
    interview_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> InterviewDetailResponse:
    interview = db.get(Interview, interview_id)
    if interview is None or interview.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Interview not found.")
    return _load_detail(db, interview)


@router.websocket("/interview/live/{interview_id}")
async def interview_live_ws(
    websocket: WebSocket,
    interview_id: uuid.UUID,
    token: str = Query(default=""),
    modality: str = Query(default="audio"),
) -> None:
    """Server-mediated Gemini Live API proxy supporting bidirectional PCM audio and text.

    Keeps GEMINI_API_KEY strictly on the backend and emits safe status/error messages.
    """
    await websocket.accept()
    try:
        payload = decode_access_token(token)
        user_uuid = uuid.UUID(str(payload.get("sub")))
    except Exception:
        await websocket.send_json({"type": "error", "detail": "Invalid authentication token."})
        await websocket.close(code=4401)
        return

    with SessionLocal() as db:
        interview = db.get(Interview, interview_id)
        if interview is None or interview.user_id != user_uuid:
            await websocket.send_json({"type": "error", "detail": "Interview session not found."})
            await websocket.close(code=4404)
            return
        if interview.mode == "voice" and not interview.consent_audio:
            await websocket.send_json({"type": "error", "detail": "Audio consent required."})
            await websocket.close(code=4403)
            return
        interview_type = interview.interview_type
        interview_mode = interview.mode

    if not is_gemini_configured():
        await websocket.send_json(
            {
                "type": "status",
                "gemini_live": False,
                "fallback": "browser_speech",
                "detail": "GEMINI_API_KEY is not configured; using browser speech + server session evaluator.",
            }
        )
        try:
            while True:
                msg = await websocket.receive_json()
                if msg.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                elif msg.get("type") == "close":
                    break
        except WebSocketDisconnect:
            return
        return

    want_audio = (modality == "audio" and interview_mode == "voice")
    client = genai.Client(api_key=settings.gemini_api_key.strip(), http_options={"api_version": "v1beta"})

    if want_audio:
        live_config = types.LiveConnectConfig(
            response_modalities=[types.Modality.AUDIO],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
                )
            ),
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            system_instruction=types.Content(
                parts=[
                    types.Part(
                        text=(
                            f"You are conducting a concise, supportive {interview_type} placement mock interview. "
                            "Ask one question or contextual follow-up at a time and keep responses under 3 sentences."
                        )
                    )
                ]
            ),
        )
    else:
        live_config = types.LiveConnectConfig(
            response_modalities=[types.Modality.TEXT],
            system_instruction=types.Content(
                parts=[
                    types.Part(
                        text=(
                            f"You are conducting a concise, supportive {interview_type} placement mock interview. "
                            "Ask one question or contextual follow-up at a time and keep responses under 3 sentences."
                        )
                    )
                ]
            ),
        )

    try:
        async with client.aio.live.connect(model=settings.gemini_live_model, config=live_config) as live_session:
            await websocket.send_json(
                {
                    "type": "status",
                    "gemini_live": True,
                    "model": settings.gemini_live_model,
                    "modality": "audio" if want_audio else "text",
                    "detail": "Connected to Gemini Live API.",
                }
            )

            async def forward_from_client() -> None:
                while True:
                    data = await websocket.receive_json()
                    msg_type = data.get("type")
                    if msg_type == "audio" and data.get("data"):
                        pcm_bytes = base64.b64decode(str(data["data"]))
                        await live_session.send_realtime_input(
                            audio=types.Blob(data=pcm_bytes, mime_type="audio/pcm;rate=16000")
                        )
                    elif msg_type == "text" and data.get("text"):
                        await live_session.send_client_content(
                            turns=types.Content(role="user", parts=[types.Part(text=str(data["text"]))]),
                            turn_complete=True,
                        )
                    elif msg_type == "ping":
                        await websocket.send_json({"type": "pong"})
                    elif msg_type == "close":
                        break

            async def forward_from_gemini() -> None:
                async for response in live_session.receive():
                    server_content = getattr(response, "server_content", None)
                    if not server_content:
                        continue
                    in_tr = getattr(server_content, "input_transcription", None)
                    if in_tr and getattr(in_tr, "text", None):
                        await websocket.send_json({"type": "user_transcript", "text": in_tr.text})
                    out_tr = getattr(server_content, "output_transcription", None)
                    if out_tr and getattr(out_tr, "text", None):
                        await websocket.send_json({"type": "ai_text", "text": out_tr.text})
                    model_turn = getattr(server_content, "model_turn", None)
                    if model_turn:
                        for part in model_turn.parts:
                            if getattr(part, "inline_data", None) and getattr(part.inline_data, "data", None):
                                raw_audio = part.inline_data.data
                                b64 = (
                                    base64.b64encode(raw_audio).decode("ascii")
                                    if isinstance(raw_audio, (bytes, bytearray))
                                    else str(raw_audio)
                                )
                                await websocket.send_json(
                                    {
                                        "type": "ai_audio",
                                        "data": b64,
                                        "mime_type": part.inline_data.mime_type or "audio/pcm;rate=24000",
                                    }
                                )
                            if getattr(part, "text", None):
                                await websocket.send_json({"type": "ai_text", "text": part.text})
                    if getattr(server_content, "turn_complete", False):
                        await websocket.send_json({"type": "turn_complete"})

            await asyncio.gather(forward_from_client(), forward_from_gemini())
    except WebSocketDisconnect:
        return
    except Exception as exc:
        logger.warning("Gemini Live WebSocket closed with fallback (%s)", type(exc).__name__)
        try:
            await websocket.send_json(
                {
                    "type": "status",
                    "gemini_live": False,
                    "fallback": "browser_speech",
                    "detail": "Gemini Live stream unavailable; switched to browser speech fallback.",
                }
            )
        except Exception:
            pass
