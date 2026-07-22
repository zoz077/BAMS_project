"""
Schemas for instructor/committee actions on an enrollment
(updating attendance, formative grade, final grade).
"""
from pydantic import BaseModel, Field

from app.models.enrollment import EnrollmentStatus


class AttendanceUpdate(BaseModel):
    attendance_percentage: float = Field(ge=0, le=100)


class FormativeGradeUpdate(BaseModel):
    formative_grade: float = Field(ge=0, le=50)


class FinalGradeUpdate(BaseModel):
    final_grade: float = Field(ge=0, le=50)


class EnrollmentOut(BaseModel):
    course_id: int
    semester: str
    attendance_percentage: float
    formative_grade: float | None
    final_grade: float | None
    status: EnrollmentStatus

    class Config:
        from_attributes = True


class EnrollmentDetailOut(BaseModel):
    id: int
    student_id: int
    student_name: str
    course_id: int
    course_name: str
    semester: str
    attendance_percentage: float
    formative_grade: float | None
    final_grade: float | None
    status: EnrollmentStatus