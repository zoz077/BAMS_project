"""
Attendance business logic:
- 7% absence -> first warning
- 14% absence -> second warning
- >14% absence -> fail by attendance (never reaches committee)
"""
from enum import Enum


class AttendanceWarningLevel(str, Enum):
    NONE = "none"
    FIRST_WARNING = "first_warning"
    SECOND_WARNING = "second_warning"
    FAILED_ATTENDANCE = "failed_attendance"


def evaluate_attendance(absence_percentage: float) -> AttendanceWarningLevel:
    """
    Given a student's absence percentage for a course, return the
    corresponding warning level based on the fixed thresholds.
    """
    if absence_percentage > 14:
        return AttendanceWarningLevel.FAILED_ATTENDANCE
    if absence_percentage >= 14:
        return AttendanceWarningLevel.SECOND_WARNING
    if absence_percentage >= 7:
        return AttendanceWarningLevel.FIRST_WARNING
    return AttendanceWarningLevel.NONE


def is_failed_by_attendance(absence_percentage: float) -> bool:
    """True if the student has exceeded the maximum allowed absence."""
    return absence_percentage > 14