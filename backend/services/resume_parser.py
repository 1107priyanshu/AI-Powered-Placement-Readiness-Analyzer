from __future__ import annotations

import io
import re
import uuid
import zipfile
from pathlib import Path

import docx
import pymupdf as fitz
from PIL import Image
import pytesseract

from core.config import ROOT_DIR, settings
from services.skill_taxonomy import display_skill, extract_skills_from_text, normalize_skill

UPLOAD_ROOT = ROOT_DIR / "storage" / "uploads"

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4}\b")
URL_RE = re.compile(r"https?://\S+|www\.\S+|linkedin\.com/\S+|github\.com/\S+", re.IGNORECASE)

SECTION_HEADERS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "profile", "objective", "about me", "career objective"),
    "education": ("education", "academic background", "academics", "qualifications"),
    "experience": ("experience", "work experience", "employment", "internship", "internships", "work history"),
    "projects": ("projects", "academic projects", "personal projects", "key projects"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tools & technologies"),
    "certifications": ("certifications", "certificates", "licenses", "achievements", "awards"),
}

DEGREE_RE = re.compile(
    r"\b(b\.?tech|b\.?e\.?|b\.?sc|b\.?com|b\.?a\.?|m\.?tech|m\.?sc|m\.?ca|m\.?ba|ph\.?d|bachelor|master|diploma|cgpa|gpa)\b",
    re.IGNORECASE,
)


def validate_resume_file(filename: str, content_type: str | None, data: bytes) -> str:
    """Validate extension, size, and file magic bytes. Returns normalized extension."""
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if not data:
        raise ValueError("Uploaded file is empty.")
    if len(data) > max_bytes:
        raise ValueError(f"File exceeds the {settings.max_upload_mb} MB upload limit.")

    lower_name = (filename or "").lower().strip()
    if lower_name.endswith(".pdf"):
        if not data.lstrip().startswith(b"%PDF"):
            raise ValueError("File extension is .pdf but the file header is not a valid PDF.")
        return ".pdf"

    if lower_name.endswith(".docx"):
        if not data.startswith(b"PK"):
            raise ValueError("File extension is .docx but the file is not a valid DOCX archive.")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise ValueError("Invalid DOCX file: missing word/document.xml.")
        except zipfile.BadZipFile as exc:
            raise ValueError("Corrupted DOCX archive.") from exc
        return ".docx"

    raise ValueError("Only .pdf and .docx resumes are supported.")


def save_resume_bytes(user_id: uuid.UUID, ext: str, data: bytes) -> Path:
    """Save validated upload bytes under storage/uploads/<user_id>/<uuid><ext>."""
    user_dir = UPLOAD_ROOT / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / f"{uuid.uuid4()}{ext}"
    target.write_bytes(data)
    return target


def extract_text_from_pdf(data: bytes) -> tuple[str, str]:
    """Extract text via PyMuPDF with OCR fallback for scanned PDFs."""
    text_parts: list[str] = []
    with fitz.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            page_text = page.get_text("text") or ""
            if page_text.strip():
                text_parts.append(page_text)

        combined = "\n".join(text_parts).strip()
        if len(combined) >= 80:
            return combined, "parsed"

        # Scanned PDF fallback via pytesseract
        ocr_parts: list[str] = []
        ocr_failed = False
        for page in doc:
            try:
                pix = page.get_pixmap(dpi=200)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                ocr_text = pytesseract.image_to_string(img)
                if ocr_text.strip():
                    ocr_parts.append(ocr_text)
            except Exception:
                ocr_failed = True
                break

        ocr_combined = "\n".join(ocr_parts).strip()
        if len(ocr_combined) >= 40:
            return ocr_combined, "parsed_ocr"
        if combined:
            return combined, "parsed_partial"
        return "", "ocr_unavailable" if ocr_failed else "empty_text"


def extract_text_from_docx(data: bytes) -> tuple[str, str]:
    """Extract paragraphs and tables from a DOCX file."""
    doc = docx.Document(io.BytesIO(data))
    lines: list[str] = []
    for para in doc.paragraphs:
        if para.text.strip():
            lines.append(para.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                lines.append(" | ".join(dict.fromkeys(cells)))
    text = "\n".join(lines).strip()
    return (text, "parsed") if text else ("", "empty_text")


def extract_resume_text(ext: str, data: bytes) -> tuple[str, str]:
    if ext == ".pdf":
        return extract_text_from_pdf(data)
    if ext == ".docx":
        return extract_text_from_docx(data)
    raise ValueError(f"Unsupported extension: {ext}")


def _detect_section(line: str) -> str | None:
    cleaned = re.sub(r"[:\-_|#*]+", "", line.strip().lower()).strip()
    if not cleaned or len(cleaned) > 45:
        return None
    for section, headers in SECTION_HEADERS.items():
        if cleaned in headers:
            return section
    return None


def _extract_name(lines: list[str], email: str | None) -> str | None:
    skip_words = {"resume", "curriculum vitae", "cv", "profile", "summary", "contact"}
    for line in lines[:8]:
        candidate = line.strip()
        if not candidate or len(candidate) < 3 or len(candidate) > 65:
            continue
        low = candidate.lower()
        if low in skip_words or EMAIL_RE.search(candidate) or PHONE_RE.search(candidate) or URL_RE.search(candidate):
            continue
        if any(ch.isdigit() for ch in candidate):
            continue
        words = candidate.split()
        if 1 <= len(words) <= 5 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
            return candidate
    if email:
        local = email.split("@")[0]
        parts = [p for p in re.split(r"[._-]+", local) if p.isalpha() and len(p) > 1]
        if 1 <= len(parts) <= 3:
            return " ".join(p.title() for p in parts)
    return None


def _clean_entries(lines: list[str], limit: int = 12) -> list[str]:
    entries: list[str] = []
    for raw in lines:
        cleaned = re.sub(r"^[•●▪\-\*\s]+", "", raw).strip()
        if len(cleaned) >= 4:
            entries.append(cleaned)
        if len(entries) >= limit:
            break
    return entries


def parse_resume_structure(raw_text: str) -> dict:
    """Parse structured candidate JSON strictly from extracted resume text without inventing missing facts."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]

    email_match = EMAIL_RE.search(raw_text)
    phone_match = PHONE_RE.search(raw_text)
    email = email_match.group(0) if email_match else None
    phone = phone_match.group(0).strip() if phone_match else None
    full_name = _extract_name(lines, email)

    sections: dict[str, list[str]] = {k: [] for k in SECTION_HEADERS}
    current: str | None = None
    for line in lines:
        detected = _detect_section(line)
        if detected:
            current = detected
            continue
        if current:
            sections[current].append(line)

    education = _clean_entries(sections["education"], limit=10)
    if not education:
        education = _clean_entries([ln for ln in lines if DEGREE_RE.search(ln)], limit=6)

    experience = _clean_entries(sections["experience"], limit=15)
    projects = _clean_entries(sections["projects"], limit=12)
    certifications = _clean_entries(sections["certifications"], limit=10)
    summary = " ".join(sections["summary"][:4]).strip() or None

    canonical_skills = extract_skills_from_text(raw_text)
    if sections["skills"]:
        skill_blob = ", ".join(sections["skills"])
        for token in re.split(r"[,|•·/;\n]+", skill_blob):
            tok = token.strip()
            if 2 <= len(tok) <= 35 and not any(w in tok.lower() for w in ("years", "experience", "proficient")):
                norm = normalize_skill(tok)
                if norm not in canonical_skills and len(norm.split()) <= 3:
                    # Only include tokens already known in taxonomy or short clean technical phrases
                    pass
    skills_display = [display_skill(s) for s in canonical_skills]

    structured = {
        "full_name": full_name,
        "contact": {"email": email, "phone": phone},
        "summary": summary,
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "skills": skills_display,
        "canonical_skills": canonical_skills,
        "word_count": len(raw_text.split()),
        "sections_detected": [k for k, v in sections.items() if v],
    }

    return {
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "summary": summary,
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "skills": canonical_skills,
        "structured_profile": structured,
    }
