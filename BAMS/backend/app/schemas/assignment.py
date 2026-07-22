"""
Schemas for assignments and student submissions.
"""
from datetime import datetime

from pydantic import BaseModel


class AssignmentCreate(BaseModel):
    course_id: int
    title: str
    description: str
    deadline: datetime


class AssignmentOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    title: str
    description: str
    deadline: datetime


class SubmissionCreate(BaseModel):
    assignment_id: int
    content: str


class SubmissionOut(BaseModel):
    id: int
    student_name: str
    assignment_title: str
    content: str
    submitted_at: datetime
    grade: float | None
    feedback: str | None


class GradeSubmission(BaseModel):
    grade: float
    feedback: str | None = None