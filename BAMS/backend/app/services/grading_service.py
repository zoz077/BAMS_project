"""
Grading business logic:
- Formative grade < 14 -> automatically "ineligible", never reaches the committee
- Formative grade >= 14 -> eligible, forwarded to committee for final grade
- Total (formative + final) >= 50 -> passed
- Total 45-49 -> pending review (committee manually decides)
- Total < 45 -> failed (retakes as exam-only next semester)
"""
from app.models.enrollment import EnrollmentStatus
from app.services.attendance_service import is_failed_by_attendance

FORMATIVE_ELIGIBILITY_THRESHOLD = 14
PASS_THRESHOLD = 50
PENDING_REVIEW_MIN = 45


def is_eligible_by_formative(formative_grade: float) -> bool:
    """A student below this formative grade never reaches the committee."""
    return formative_grade >= FORMATIVE_ELIGIBILITY_THRESHOLD


def compute_enrollment_status(
    attendance_percentage: float,
    formative_grade: float | None,
    final_grade: float | None,
) -> EnrollmentStatus:
    """
    Determine the current status of an enrollment based on all
    available data so far. This can be called at any point in the
    semester (partial data) or at the end (full data).
    """
    if is_failed_by_attendance(attendance_percentage):
        return EnrollmentStatus.FAILED_ATTENDANCE

    if formative_grade is not None and not is_eligible_by_formative(formative_grade):
        return EnrollmentStatus.INELIGIBLE_FORMATIVE

    if formative_grade is None or final_grade is None:
        return EnrollmentStatus.IN_PROGRESS

    total = formative_grade + final_grade

    if total >= PASS_THRESHOLD:
        return EnrollmentStatus.PASSED
    if total >= PENDING_REVIEW_MIN:
        return EnrollmentStatus.PENDING_REVIEW
    return EnrollmentStatus.FAILED