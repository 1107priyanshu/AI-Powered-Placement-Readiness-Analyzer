from fastapi import APIRouter

from api.v1.endpoints import (
    analysis,
    auth,
    dashboard,
    health,
    interview,
    jobs,
    readiness,
    resume,
    roadmap,
    skills,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(resume.router)
api_router.include_router(jobs.router)
api_router.include_router(analysis.router)
api_router.include_router(skills.router)
api_router.include_router(interview.router)
api_router.include_router(readiness.router)
api_router.include_router(roadmap.router)
api_router.include_router(dashboard.router)
