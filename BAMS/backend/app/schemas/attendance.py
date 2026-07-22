from pydantic import BaseModel, ConfigDict
from datetime import datetime
from enum import Enum

class AttendanceStatus(str, Enum):
    PRESENT = "present"
    ABSENT = "absent"
    LATE = "late"
    EXCUSED = "excused"

class AttendanceBase(BaseModel):
    student_id: int
    course_id: int
    status: AttendanceStatus
    date: datetime | None = None

class AttendanceCreate(AttendanceBase):
    pass

class AttendanceBulkCreate(BaseModel):
    course_id: int
    date: datetime
    records: list[dict]  # يحتوي على [{"student_id": 1, "status": "present"}]

class AttendanceResponse(AttendanceBase):
    id: int
    date: datetime

    model_config = ConfigDict(from_attributes=True)