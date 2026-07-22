import enum
from sqlalchemy import ForeignKey, Float, String, Enum, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from datetime import datetime

class AssessmentType(str, enum.Enum):
    QUIZ = "quiz"
    MIDTERM = "midterm"
    ASSIGNMENT = "assignment"
    LAB = "lab"
    PROJECT = "project"

class Grade(Base):
    __tablename__ = "grades"

    id: Mapped[int] = mapped_column(primary_key=True)
    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    
    grade_value: Mapped[float] = mapped_column(Float, nullable=False)      # الدرجة التي حصل عليها
    max_value: Mapped[float] = mapped_column(Float, default=10.0)          # الدرجة العظمى للاختبار (مثلاً من 10 أو 20)
    assessment_type: Mapped[AssessmentType] = mapped_column(Enum(AssessmentType), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Relationships
    student: Mapped["Student"] = relationship()
    course: Mapped["Course"] = relationship()