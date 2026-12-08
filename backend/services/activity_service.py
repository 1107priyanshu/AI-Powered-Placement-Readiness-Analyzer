from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from models.activity import UserActivity


def log_activity(
    db: Session,
    user_id: uuid.UUID,
    activity_type: str,
    summary: str,
    entity_type: str | None = None,
    entity_id: uuid.UUID | None = None,
    metadata: dict | None = None,
) -> UserActivity:
    """Append an activity log row for the student."""
    item = UserActivity(
        user_id=user_id,
        activity_type=activity_type,
        summary=summary,
        entity_type=entity_type,
        entity_id=entity_id,
        metadata_json=metadata,
    )
    db.add(item)
    return item
