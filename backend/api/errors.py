from fastapi import HTTPException, status

FOUNDATION_DETAIL = (
    "This endpoint is registered and its request body is validated. "
    "The service behind it is not active in the foundation phase."
)


def not_implemented() -> None:
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=FOUNDATION_DETAIL)
