"""
Make-up Class Request Model - an instructor's request to hold an
extra lecture for a course on a specific date/room, outside the
regular weekly schedule.
"""
import enum
from datetime import datetime, date, time

from sqlalchemy import String, ForeignKey, Enum, Date, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class MakeupRequestStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class MakeupClassRequest(Base):
    __tablename__ = "makeup_class_requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id"), nullable=False)
    requested_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    room: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[MakeupRequestStatus] = mapped_column(
        Enum(MakeupRequestStatus), default=MakeupRequestStatus.PENDING
    )

    course: Mapped["Course"] = relationship()