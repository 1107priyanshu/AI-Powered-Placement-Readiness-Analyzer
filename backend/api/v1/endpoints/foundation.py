import uuid

from fastapi import APIRouter

from api.errors import not_implemented
from schemas.requests import AnalysisCreate, InterviewCreate, JobCreate, RoadmapGenerate, RoadmapTaskUpdate

router = APIRouter(tags=["foundation"])


@router.post("/resumes", status_code=501)
def create_resume_record() -> None:
    """Reserved for multipart upload in the parsing phase."""
    not_implemented()


@router.post("/jobs", status_code=501)
def create_job(_payload: JobCreate) -> None:
    not_implemented()


@router.post("/analyses", status_code=501)
def create_analysis(_payload: AnalysisCreate) -> None:
    not_implemented()


@router.post("/interviews", status_code=501)
def start_interview(_payload: InterviewCreate) -> None:
    not_implemented()


@router.post("/roadmaps", status_code=501)
def generate_roadmap(_payload: RoadmapGenerate) -> None:
    not_implemented()


@router.patch("/roadmap/tasks/{task_id}", status_code=501)
def update_roadmap_task(task_id: uuid.UUID, _payload: RoadmapTaskUpdate) -> None:
    not_implemented()
