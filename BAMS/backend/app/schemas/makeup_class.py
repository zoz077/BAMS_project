"""
Schemas for make-up class requests.
"""
from datetime import date, time

from pydantic import BaseModel

from app.models.makeup_class import MakeupRequestStatus


class MakeupRequestCreate(BaseModel):
    course_id: int
    requested_date: date
    start_time: time
    end_time: time
    room: str


class MakeupRequestOut(BaseModel):
    id: int
    course_name: str
    requested_date: date
    start_time: time
    end_time: time
    room: str
    status: MakeupRequestStatus