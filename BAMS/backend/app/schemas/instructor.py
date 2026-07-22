"""
Schemas for the instructor dashboard: course overview stats,
weekly schedule, and sending notifications to students.
"""
from datetime import time

from pydantic import BaseModel


class CourseStatsOut(BaseModel):
    course_id: int
    course_code: str
    course_name: str
    student_count: int
    average_attendance_percentage: float


class LectureOut(BaseModel):
    course_id: int
    course_name: str
    day_of_week: int
    start_time: time
    end_time: time
    room: str

    class Config:
        from_attributes = True


class NotificationCreate(BaseModel):
    student_id: int
    message: str

class NotificationOut(BaseModel):
    id: int
    student_id: int
    message: str
    is_read: bool

    class Config:
        from_attributes = True


class NotificationBroadcastCreate(BaseModel):
    student_ids: list[int]
    message: str


class CourseNotificationCreate(BaseModel):
    course_id: int
    message: str
class CourseNotificationCreate(BaseModel):
    course_id: int
    message: str