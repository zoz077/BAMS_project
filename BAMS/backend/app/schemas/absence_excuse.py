from pydantic import BaseModel, ConfigDict
from datetime import datetime

class AbsenceExcuseBase(BaseModel):
    absence_date: datetime
    reason: str
    file_url: str | None = None

class AbsenceExcuseCreate(AbsenceExcuseBase):
    course_id: int
    student_id: int

class AbsenceExcuseUpdateStatus(BaseModel):
    status: str  # "Approved" or "Rejected"

class AbsenceExcuseResponse(AbsenceExcuseBase):
    id: int
    student_id: int
    course_id: int
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)