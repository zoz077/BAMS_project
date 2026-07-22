"""
Committee router: enter final grades and review pending enrollments.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies import require_role
from app.models.user import User, UserRole
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.schemas.enrollment import FinalGradeUpdate, EnrollmentDetailOut
from app.services.grading_service import compute_enrollment_status

router = APIRouter(prefix="/committee", tags=["Committee"])


def _serialize_enrollment(e: Enrollment) -> dict:
    return {
        "id": e.id,
        "student_id": e.student_id,
        "student_name": e.student.full_name,
        "course_id": e.course_id,
        "course_name": e.course.name,
        "semester": e.semester,
        "attendance_percentage": e.attendance_percentage,
        "formative_grade": e.formative_grade,
        "final_grade": e.final_grade,
        "status": e.status,
    }


@router.put("/enrollments/{enrollment_id}/final-grade", response_model=EnrollmentDetailOut)
def update_final_grade(
    enrollment_id: int,
    data: FinalGradeUpdate,
    current_user: User = Depends(require_role(UserRole.COMMITTEE)),
    db: Session = Depends(get_db),
):
    enrollment = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
    if enrollment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")

    enrollment.final_grade = data.final_grade
    enrollment.status = compute_enrollment_status(
        enrollment.attendance_percentage,
        enrollment.formative_grade,
        enrollment.final_grade,
    )
    db.commit()
    db.refresh(enrollment)
    return _serialize_enrollment(enrollment)


@router.get("/pending-review", response_model=list[EnrollmentDetailOut])
def get_pending_review(
    current_user: User = Depends(require_role(UserRole.COMMITTEE)),
    db: Session = Depends(get_db),
):
    """List enrollments with a total grade of 45-49, needing manual committee review."""
    enrollments = db.query(Enrollment).filter(Enrollment.status == EnrollmentStatus.PENDING_REVIEW).all()
    return [_serialize_enrollment(e) for e in enrollments]