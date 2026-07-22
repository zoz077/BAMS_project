"""
Schemas for course creation and output.
"""
from pydantic import BaseModel


class CourseCreate(BaseModel):
    code: str
    name: str
    credit_hours: int
    stage: int
    college: str


class CourseOut(CourseCreate):
    id: int

    class Config:
        from_attributes = True