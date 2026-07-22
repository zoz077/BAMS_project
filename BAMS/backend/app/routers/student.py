"""
Student router: profile, enrollments (grades/attendance), quick stats,
assignments, materials, office hours, absence excuses, and notifications.
All endpoints only return data belonging to the currently logged-in student.
"""
import os
import shutil

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies import require_role
from app.models.user import User, UserRole
from app.models.student import Student
from app.models.enrollment import Enrollment
from app.models.assignment import Assignment, Submission
from app.models.material import CourseMaterial
from app.models.office_hours import OfficeHourSlot, OfficeHourBooking
from app.models.excuse import AbsenceExcuse, ExcuseStatus
from app.models.notification import Notification

from app.schemas.student import StudentProfileOut, EnrollmentOut, QuickStatsOut
from app.schemas.assignment import AssignmentOut, SubmissionCreate
from app.schemas.material import MaterialOut
from app.schemas.office_hours import SlotOut, BookingCreate

from app.services.gpa_service import compute_quick_stats

router = APIRouter(prefix="/student", tags=["Student"])


def _get_student_profile(current_user: User, db: Session) -> Student:
    student = db.query(Student).filter(Student.user_id == current_user.id).first()
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student profile not found")
    return student


# ============================================================
# Profile, enrollments, quick stats
# ============================================================

@router.get("/me/profile", response_model=StudentProfileOut)
def get_my_profile(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    return _get_student_profile(current_user, db)


@router.get("/me/enrollments", response_model=list[EnrollmentOut])
def get_my_enrollments(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    student = _get_student_profile(current_user, db)
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    return [
        {
            "id": e.id,
            "course_id": e.course_id,
            "course_name": e.course.name,
            "semester": e.semester,
            "attendance_percentage": e.attendance_percentage,
            "formative_grade": e.formative_grade,
            "final_grade": e.final_grade,
            "status": e.status,
        }
        for e in enrollments
    ]


@router.get("/me/stats", response_model=QuickStatsOut)
def get_my_quick_stats(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    student = _get_student_profile(current_user, db)
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    return compute_quick_stats(enrollments)


# ============================================================
# Assignments
# ============================================================

@router.get("/assignments", response_model=list[AssignmentOut])
def list_available_assignments(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """List assignments for all courses this student is enrolled in."""
    student = _get_student_profile(current_user, db)
    course_ids = [
        e.course_id for e in
        db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    ]
    assignments = db.query(Assignment).filter(Assignment.course_id.in_(course_ids)).all()
    return [
        {
            "id": a.id,
            "course_id": a.course_id,
            "course_name": a.course.name,
            "title": a.title,
            "description": a.description,
            "deadline": a.deadline,
        }
        for a in assignments
    ]


@router.post("/assignments/submit")
def submit_assignment(
    data: SubmissionCreate,
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    student = _get_student_profile(current_user, db)
    submission = Submission(
        assignment_id=data.assignment_id,
        student_id=student.id,
        content=data.content,
    )
    db.add(submission)
    db.commit()
    return {"message": "Assignment submitted."}


@router.get("/me/submissions")
def list_my_submissions(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """List this student's own submissions, with grade/feedback if graded."""
    student = _get_student_profile(current_user, db)
    submissions = db.query(Submission).filter(Submission.student_id == student.id).all()
    return [
        {
            "id": s.id,
            "assignment_title": s.assignment.title,
            "content": s.content,
            "grade": s.grade,
            "feedback": s.feedback,
        }
        for s in submissions
    ]


# ============================================================
# Course materials
# ============================================================

@router.get("/materials", response_model=list[MaterialOut])
def list_available_materials(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """List all course materials for courses this student is enrolled in."""
    student = _get_student_profile(current_user, db)
    course_ids = [
        e.course_id for e in
        db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    ]
    materials = db.query(CourseMaterial).filter(CourseMaterial.course_id.in_(course_ids)).all()
    return [
        {
            "id": m.id,
            "course_id": m.course_id,
            "course_name": m.course.name,
            "title": m.title,
            "material_type": m.material_type,
            "url_or_path": m.url_or_path,
            "uploaded_at": m.uploaded_at,
        }
        for m in materials
    ]


# ============================================================
# Office hours
# ============================================================

@router.get("/me/instructors")
def list_my_instructors(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """List distinct instructors teaching this student's enrolled courses."""
    student = _get_student_profile(current_user, db)
    enrollments = db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    seen = {}
    for e in enrollments:
        instructor = e.course.instructor
        if instructor is not None:
            seen[instructor.id] = instructor.full_name
    return [{"instructor_id": iid, "instructor_name": name} for iid, name in seen.items()]


@router.get("/office-hours/{instructor_id}", response_model=list[SlotOut])
def get_instructor_office_hours(
    instructor_id: int,
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """View a specific instructor's available office-hour slots."""
    return db.query(OfficeHourSlot).filter(OfficeHourSlot.instructor_id == instructor_id).all()


@router.post("/office-hours/book")
def book_office_hour(
    data: BookingCreate,
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """Book a slot with a specific requested time and optional note."""
    student = _get_student_profile(current_user, db)
    booking = OfficeHourBooking(
        slot_id=data.slot_id,
        student_id=student.id,
        requested_time=data.requested_time,
        note=data.note,
    )
    db.add(booking)
    db.commit()
    return {"message": "Booking submitted, awaiting confirmation."}


@router.get("/me/office-hours/bookings")
def list_my_office_hour_bookings(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """List this student's own office-hour bookings and their status."""
    student = _get_student_profile(current_user, db)
    bookings = db.query(OfficeHourBooking).filter(OfficeHourBooking.student_id == student.id).all()
    return [
        {
            "id": b.id,
            "instructor_name": b.slot.instructor.full_name,
            "day_of_week": b.slot.day_of_week,
            "requested_time": b.requested_time,
            "note": b.note,
            "status": b.status,
        }
        for b in bookings
    ]


# ============================================================
# Absence excuses (submitted as a report file, instructor forwards,
# admin makes the final decision on the excused percentage)
# ============================================================

@router.post("/excuses")
def submit_excuse(
    enrollment_id: int = Form(...),
    reason: str = Form(...),
    report: UploadFile = File(...),
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """Submit an absence excuse report file, pending instructor review."""
    os.makedirs("uploads/excuses", exist_ok=True)
    file_path = f"uploads/excuses/{enrollment_id}_{report.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(report.file, buffer)

    excuse = AbsenceExcuse(
        enrollment_id=enrollment_id,
        reason=reason,
        report_path=f"/{file_path}",
        status=ExcuseStatus.PENDING_INSTRUCTOR,
    )
    db.add(excuse)
    db.commit()
    return {"message": "Excuse report submitted, awaiting instructor review."}


@router.get("/me/excuses")
def list_my_excuses(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """List this student's own excuse submissions and their status."""
    student = _get_student_profile(current_user, db)
    enrollment_ids = [
        e.id for e in
        db.query(Enrollment).filter(Enrollment.student_id == student.id).all()
    ]
    excuses = db.query(AbsenceExcuse).filter(AbsenceExcuse.enrollment_id.in_(enrollment_ids)).all()
    return [
        {
            "id": ex.id,
            "course_name": ex.enrollment.course.name,
            "reason": ex.reason,
            "report_path": ex.report_path,
            "percentage_to_excuse": ex.percentage_to_excuse,
            "status": ex.status,
        }
        for ex in excuses
    ]


# ============================================================
# Notifications
# ============================================================

@router.get("/notifications")
def list_my_notifications(
    current_user: User = Depends(require_role(UserRole.STUDENT)),
    db: Session = Depends(get_db),
):
    """List all notifications sent to this student, most recent first."""
    student = _get_student_profile(current_user, db)
    notifications = (
        db.query(Notification)
        .filter(Notification.student_id == student.id)
        .order_by(Notification.created_at.desc())
        .all()
    )
    return [
        {
            "id": n.id,
            "message": n.message,
            "is_read": n.is_read,
            "created_at": n.created_at,
        }
        for n in notifications
    ]
