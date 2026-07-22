"""
Absence Excuse Model - a student's justification for absence, submitted
as a report file for instructor approval and forwarded to admin for
the final decision on how much attendance percentage to excuse.
"""
import enum
from datetime import datetime

from sqlalchemy import String, ForeignKey, Enum, DateTime, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class ExcuseStatus(str, enum.Enum):
    PENDING_INSTRUCTOR = "pending_instructor"
    PENDING_ADMIN = "pending_admin"
    APPROVED = "approved"
    REJECTED = "rejected"


class AbsenceExcuse(Base):
    __tablename__ = "absence_excuses"

    id: Mapped[int] = mapped_column(primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("enrollments.id"), nullable=False)
    reason: Mapped[str] = mapped_column(String(500), nullable=False)
    report_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    percentage_to_excuse: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[ExcuseStatus] = mapped_column(Enum(ExcuseStatus), default=ExcuseStatus.PENDING_INSTRUCTOR)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    enrollment: Mapped["Enrollment"] = relationship()
