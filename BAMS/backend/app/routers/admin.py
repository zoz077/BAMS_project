"""
Admin router: manage courses, view all students, and make the final
decision on absence excuses forwarded by instructors.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies import require_role
from app.models.user import User, UserRole
from app.models.course import Course
from app.models.student import Student
from app.models.excuse import AbsenceExcuse, ExcuseStatus
from app.services.grading_service import compute_enrollment_status

from app.schemas.course import CourseCreate, CourseOut
from app.schemas.student import StudentProfileOut
from app.schemas.excuse import AdminExcuseDecision

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.post("/courses", response_model=CourseOut)
def create_course(
    data: CourseCreate,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    course = Course(**data.model_dump())
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


@router.get("/students", response_model=list[StudentProfileOut])
def list_all_students(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    return db.query(Student).all()


@router.get("/excuses/pending")
def list_pending_admin_excuses(
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """List excuses forwarded by instructors, awaiting the admin's final decision."""
    excuses = db.query(AbsenceExcuse).filter(AbsenceExcuse.status == ExcuseStatus.PENDING_ADMIN).all()
    return [
        {
            "id": e.id,
            "student_name": e.enrollment.student.full_name,
            "course_name": e.enrollment.course.name,
            "reason": e.reason,
            "report_path": e.report_path,
        }
        for e in excuses
    ]


@router.put("/excuses/{excuse_id}/decide")
def decide_excuse(
    excuse_id: int,
    data: AdminExcuseDecision,
    current_user: User = Depends(require_role(UserRole.ADMIN)),
    db: Session = Depends(get_db),
):
    """Admin sets the final excused percentage and applies it to the enrollment's attendance."""
    excuse = db.query(AbsenceExcuse).filter(AbsenceExcuse.id == excuse_id).first()
    if excuse is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Excuse not found")

    enrollment = excuse.enrollment
    enrollment.attendance_percentage = max(0, enrollment.attendance_percentage - data.percentage_to_excuse)
    enrollment.status = compute_enrollment_status(
        enrollment.attendance_percentage,
        enrollment.formative_grade,
        enrollment.final_grade,
    )

    excuse.percentage_to_excuse = data.percentage_to_excuse
    excuse.status = ExcuseStatus.APPROVED
    db.commit()
    return {"message": "Excuse approved and attendance updated."}
