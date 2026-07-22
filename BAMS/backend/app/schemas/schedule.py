from pydantic import BaseModel, ConfigDict
from datetime import time

class ScheduleBase(BaseModel):
    day_of_week: str  # e.g., "Sunday"
    start_time: time
    end_time: time
    room: str

class ScheduleCreate(ScheduleBase):
    course_id: int

class ScheduleResponse(ScheduleBase):
    id: int
    course_id: int

    model_config = ConfigDict(from_attributes=True)