"""Minimal readiness probe."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import session

router = APIRouter()


@router.get("/health/ready")
def readiness(db=Depends(session)):
    try:
        db.execute(text("SELECT 1")).scalar_one()
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Database unavailable") from exc
    return {"database": "connected", "service": "AssetDesk"}
