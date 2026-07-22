from sqlalchemy import String, Time, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from datetime import time

class Schedule(Base):
    __tablename__ = "schedules"

    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    
    day_of_week: Mapped[str] = mapped_column(String(20), nullable=False)  # e.g., "Sunday", "Monday"
    start_time: Mapped[time] = mapped_column(Time, nullable=False)       # e.g., 08:30:00
    end_time: Mapped[time] = mapped_column(Time, nullable=False)         # e.g., 10:30:00
    room: Mapped[str] = mapped_column(String(50), nullable=False)        # e.g., "Hall 5", "Lab 2"

    # Relationships
    course: Mapped["Course"] = relationship(back_populates="schedules")