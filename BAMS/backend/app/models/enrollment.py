"""
Enrollment Model - links a student to a course for a specific semester.
This is where attendance, formative grade, final grade, and academic
status are tracked per student per course.
"""
import enum

from sqlalchemy import Integer, Float, ForeignKey, Enum, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class EnrollmentStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"                  # course ongoing, no final decision yet
    INELIGIBLE_FORMATIVE = "ineligible_formative" # formative < 14, never reaches committee
    FAILED_ATTENDANCE = "failed_attendance"       # absence > 14%
    PENDING_REVIEW = "pending_review"             # total 45-49, committee reviews manually
    PASSED = "passed"                             # total >= 50
    FAILED = "failed"                             # total < 45, retakes as exam-only


class Enrollment(Base):
    __tablename__ = "enrollments"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)

    semester: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g. "2026-1"
    attempt_number: Mapped[int] = mapped_column(Integer, default=1)     # for exam-only retakes

    attendance_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    formative_grade: Mapped[float | None] = mapped_column(Float, nullable=True)  # out of 50
    final_grade: Mapped[float | None] = mapped_column(Float, nullable=True)      # out of 50

    status: Mapped[EnrollmentStatus] = mapped_column(
        Enum(EnrollmentStatus), default=EnrollmentStatus.IN_PROGRESS
    )

    student: Mapped["Student"] = relationship()
    course: Mapped["Course"] = relationship()