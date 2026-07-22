"""
Schemas for absence excuse submission and the two-stage review
(instructor forwards, admin decides the final percentage).
"""
from pydantic import BaseModel

from app.models.excuse import ExcuseStatus


class ExcuseOut(BaseModel):
    id: int
    student_name: str
    course_name: str
    reason: str
    report_path: str | None
    percentage_to_excuse: float | None
    status: ExcuseStatus


class AdminExcuseDecision(BaseModel):
    percentage_to_excuse: float
