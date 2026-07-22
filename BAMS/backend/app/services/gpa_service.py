"""
GPA and dashboard quick-stats computation based on a student's enrollments.
"""
from app.models.enrollment import Enrollment, EnrollmentStatus


def compute_quick_stats(enrollments: list[Enrollment]) -> dict:
    """
    Build the quick-stats summary shown on the student dashboard,
    from the student's full enrollment history.
    """
    passed = [e for e in enrollments if e.status == EnrollmentStatus.PASSED]
    ineligible = [
        e for e in enrollments
        if e.status in (EnrollmentStatus.INELIGIBLE_FORMATIVE, EnrollmentStatus.FAILED_ATTENDANCE)
    ]
    exam_only = [e for e in enrollments if e.status == EnrollmentStatus.FAILED]
    in_progress = [e for e in enrollments if e.status == EnrollmentStatus.IN_PROGRESS]

    graded = [e for e in passed if e.final_grade is not None and e.formative_grade is not None]
    if graded:
        gpa = sum((e.formative_grade + e.final_grade) for e in graded) / len(graded)
    else:
        gpa = 0.0

    return {
        "gpa": round(gpa, 2),
        "completed_courses": len(passed),
        "current_semester_courses": len(in_progress),
        "passed_courses": len(passed),
        "ineligible_courses": len(ineligible),
        "exam_only_courses": len(exam_only),
    }