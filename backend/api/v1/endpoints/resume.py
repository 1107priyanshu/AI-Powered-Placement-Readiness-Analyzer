from __future__ import annotations

from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.security import get_current_user
from database.session import get_db
from models.resume import Resume, ResumeProfile
from models.skill import ResumeSkill, Skill
from models.user import User
from schemas.common import ResumeDetailResponse, ResumeProfileRead, ResumeRead
from schemas.requests import ResumeProfileUpdate
from services.activity_service import log_activity
from services.resume_parser import (
    extract_resume_text,
    parse_resume_structure,
    save_resume_bytes,
    validate_resume_file,
)
from services.skill_taxonomy import display_skill, normalize_skill

router = APIRouter(tags=["resume"])


def _upsert_resume_skills(db: Session, resume_id: uuid.UUID, canonical_skills: list[str], source: str = "extracted") -> list[str]:
    existing_links = db.scalars(select(ResumeSkill).where(ResumeSkill.resume_id == resume_id)).all()
    for link in existing_links:
        db.delete(link)
    db.flush()

    unique_skills = list(dict.fromkeys(normalize_skill(s) for s in canonical_skills if s.strip()))
    if not unique_skills:
        return []

    existing_skills = {
        s.name: s for s in db.scalars(select(Skill).where(Skill.name.in_(unique_skills))).all()
    }
    display_list: list[str] = []
    for canon in unique_skills:
        skill_row = existing_skills.get(canon)
        if skill_row is None:
            skill_row = Skill(name=canon, display_name=display_skill(canon), category="extracted", aliases=[])
            db.add(skill_row)
            db.flush()
            existing_skills[canon] = skill_row
        db.add(ResumeSkill(resume_id=resume_id, skill_id=skill_row.id, proficiency="detected", source=source))
        display_list.append(skill_row.display_name)
    return display_list


def _build_detail(db: Session, resume: Resume) -> ResumeDetailResponse:
    profile = db.scalar(select(ResumeProfile).where(ResumeProfile.resume_id == resume.id))
    skill_rows = db.scalars(
        select(Skill)
        .join(ResumeSkill, ResumeSkill.skill_id == Skill.id)
        .where(ResumeSkill.resume_id == resume.id)
        .order_by(Skill.display_name)
    ).all()
    return ResumeDetailResponse(
        resume=ResumeRead.model_validate(resume),
        profile=ResumeProfileRead.model_validate(profile) if profile else None,
        skills=[s.display_name for s in skill_rows],
    )


@router.post("/resume/upload", response_model=ResumeDetailResponse, status_code=status.HTTP_201_CREATED)
@router.post("/resumes", response_model=ResumeDetailResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    data = await file.read()
    try:
        ext = validate_resume_file(file.filename or "resume", file.content_type, data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    stored_path = save_resume_bytes(current_user.id, ext, data)
    raw_text, parse_status = extract_resume_text(ext, data)
    parsed = parse_resume_structure(raw_text)

    mime_type = (
        "application/pdf"
        if ext == ".pdf"
        else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    safe_filename = Path(file.filename or f"resume{ext}").name[:260]
    resume = Resume(
        user_id=current_user.id,
        original_filename=safe_filename,
        stored_path=str(stored_path),
        mime_type=mime_type,
        file_size_bytes=len(data),
        raw_text=raw_text,
        parse_status=parse_status,
    )
    db.add(resume)
    db.flush()

    profile = ResumeProfile(
        resume_id=resume.id,
        user_id=current_user.id,
        full_name=parsed["full_name"],
        email=parsed["email"],
        phone=parsed["phone"],
        summary=parsed["summary"],
        education=parsed["education"],
        experience=parsed["experience"],
        projects=parsed["projects"],
        certifications=parsed["certifications"],
        structured_profile=parsed["structured_profile"],
    )
    db.add(profile)
    _upsert_resume_skills(db, resume.id, parsed["skills"], source="extracted")
    log_activity(
        db,
        current_user.id,
        "resume_uploaded",
        f"Uploaded and parsed resume {resume.original_filename}",
        "resume",
        resume.id,
        {"parse_status": parse_status, "skills_found": len(parsed["skills"])},
    )
    db.commit()
    db.refresh(resume)
    return _build_detail(db, resume)


@router.get("/resume/history", response_model=list[ResumeRead])
def resume_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ResumeRead]:
    rows = db.scalars(
        select(Resume).where(Resume.user_id == current_user.id).order_by(Resume.created_at.desc())
    ).all()
    return [ResumeRead.model_validate(r) for r in rows]


@router.get("/resume/{resume_id}", response_model=ResumeDetailResponse)
def get_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return _build_detail(db, resume)


@router.patch("/resume/{resume_id}/profile", response_model=ResumeDetailResponse)
def update_resume_profile(
    resume_id: uuid.UUID,
    payload: ResumeProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ResumeDetailResponse:
    resume = db.get(Resume, resume_id)
    if resume is None or resume.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    profile = db.scalar(select(ResumeProfile).where(ResumeProfile.resume_id == resume.id))
    if profile is None:
        profile = ResumeProfile(resume_id=resume.id, user_id=current_user.id)
        db.add(profile)

    if payload.full_name is not None:
        profile.full_name = payload.full_name
    if payload.email is not None:
        profile.email = payload.email
    if payload.phone is not None:
        profile.phone = payload.phone
    if payload.summary is not None:
        profile.summary = payload.summary
    if payload.education is not None:
        profile.education = payload.education
    if payload.experience is not None:
        profile.experience = payload.experience
    if payload.projects is not None:
        profile.projects = payload.projects
    if payload.certifications is not None:
        profile.certifications = payload.certifications

    updated_skills: list[str] | None = None
    if payload.skills is not None:
        updated_skills = _upsert_resume_skills(db, resume.id, payload.skills, source="student_reviewed")

    structured = dict(profile.structured_profile or {})
    structured.update(
        {
            "full_name": profile.full_name,
            "contact": {"email": profile.email, "phone": profile.phone},
            "summary": profile.summary,
            "education": profile.education or [],
            "experience": profile.experience or [],
            "projects": profile.projects or [],
            "certifications": profile.certifications or [],
        }
    )
    if updated_skills is not None:
        structured["skills"] = updated_skills
    profile.structured_profile = structured

    log_activity(
        db,
        current_user.id,
        "resume_reviewed",
        f"Reviewed extracted details for {resume.original_filename}",
        "resume",
        resume.id,
    )
    db.commit()
    db.refresh(resume)
    return _build_detail(db, resume)
