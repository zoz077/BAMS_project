"""
Schemas for office hour slots and student bookings.
"""
from datetime import time, datetime

from pydantic import BaseModel

from app.models.office_hours import BookingStatus


class SlotCreate(BaseModel):
    day_of_week: int
    start_time: time
    end_time: time


class SlotOut(BaseModel):
    id: int
    day_of_week: int
    start_time: time
    end_time: time

    class Config:
        from_attributes = True


class BookingCreate(BaseModel):
    slot_id: int
    requested_time: time
    note: str | None = None


class BookingOut(BaseModel):
    id: int
    student_name: str
    day_of_week: int
    requested_time: time
    note: str | None
    status: BookingStatus