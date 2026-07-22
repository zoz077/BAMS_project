"""
Schemas for the student's profile, enrollments, and dashboard quick stats.
"""
from pydantic import BaseModel

from app.models.enrollment import EnrollmentStatus


class StudentProfileOut(BaseModel):
    full_name: str
    college: str
    university: str
    stage: int
    section: str
    admission_year: int
    photo_url: str | None = None

    class Config:
        from_attributes = True


class EnrollmentOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    semester: str
    attendance_percentage: float
    formative_grade: float | None
    final_grade: float | None
    status: EnrollmentStatus


class QuickStatsOut(BaseModel):
    gpa: float
    completed_courses: int
    current_semester_courses: int
    passed_courses: int
    ineligible_courses: int
    exam_only_courses: int
