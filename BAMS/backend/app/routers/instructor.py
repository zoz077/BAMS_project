"""
Instructor router: dashboard stats, schedule, attendance/grade updates,
notifications, office hours, absence excuses, assignments, make-up
class requests, course materials, and one-click export.
"""
import os
import shutil
from datetime import datetime
from io import BytesIO

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from openpyxl import Workbook

from app.db.session import get_db
from app.dependencies import require_role
from app.models.user import User, UserRole
from app.models.enrollment import Enrollment
from app.models.course import Course
from app.models.lecture import Lecture
from app.models.notification import Notification
from app.models.instructor import Instructor
from app.models.office_hours import OfficeHourSlot, OfficeHourBooking, BookingStatus
from app.models.assignment import Assignment, Submission
from app.models.makeup_class import MakeupClassRequest, MakeupRequestStatus
from app.models.excuse import AbsenceExcuse, ExcuseStatus
from app.models.material import CourseMaterial, MaterialType

from app.schemas.enrollment import AttendanceUpdate, FormativeGradeUpdate, EnrollmentDetailOut
from app.schemas.instructor import (
    CourseStatsOut,
    LectureOut,
    NotificationCreate,
    NotificationOut,
    NotificationBroadcastCreate,
    CourseNotificationCreate,
)
from app.schemas.office_hours import SlotCreate, SlotOut, BookingOut
from app.schemas.assignment import AssignmentCreate, AssignmentOut, SubmissionOut, GradeSubmission
from app.schemas.makeup_class import MakeupRequestCreate, MakeupRequestOut
from app.schemas.excuse import ExcuseOut
from app.schemas.material import MaterialLinkCreate, MaterialOut

from app.services.grading_service import compute_enrollment_status

router = APIRouter(prefix="/instructor", tags=["Instructor"])


def _get_instructor(current_user: User, db: Session) -> Instructor:
    instructor = db.query(Instructor).filter(Instructor.user_id == current_user.id).first()
    if instructor is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Instructor profile not found")
    return instructor


def _get_enrollment(enrollment_id: int, db: Session) -> Enrollment:
    enrollment = db.query(Enrollment).filter(Enrollment.id == enrollment_id).first()
    if enrollment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found")
    return enrollment


def _refresh_status(enrollment: Enrollment) -> None:
    enrollment.status = compute_enrollment_status(
        enrollment.attendance_percentage,
        enrollment.formative_grade,
        enrollment.final_grade,
    )


def _serialize_enrollment(e: Enrollment) -> dict:
    """Build the API response shape for an enrollment, with names instead of raw IDs."""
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


# ============================================================
# Enrollments: list + update attendance/formative grade
# ============================================================

@router.get("/enrollments", response_model=list[EnrollmentDetailOut])
def list_enrollments(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """List all enrollments so the instructor can pick one to update."""
    enrollments = db.query(Enrollment).all()
    return [_serialize_enrollment(e) for e in enrollments]


@router.put("/enrollments/{enrollment_id}/attendance", response_model=EnrollmentDetailOut)
def update_attendance(
    enrollment_id: int,
    data: AttendanceUpdate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    enrollment = _get_enrollment(enrollment_id, db)
    enrollment.attendance_percentage = data.attendance_percentage
    _refresh_status(enrollment)
    db.commit()
    db.refresh(enrollment)
    return _serialize_enrollment(enrollment)


@router.put("/enrollments/{enrollment_id}/formative-grade", response_model=EnrollmentDetailOut)
def update_formative_grade(
    enrollment_id: int,
    data: FormativeGradeUpdate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    enrollment = _get_enrollment(enrollment_id, db)
    enrollment.formative_grade = data.formative_grade
    _refresh_status(enrollment)
    db.commit()
    db.refresh(enrollment)
    return _serialize_enrollment(enrollment)


# ============================================================
# Dashboard: course stats, schedule, next lecture
# ============================================================

@router.get("/me/courses/stats", response_model=list[CourseStatsOut])
def get_my_courses_stats(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Overview stats for every course this instructor teaches."""
    instructor = _get_instructor(current_user, db)
    courses = db.query(Course).filter(Course.instructor_id == instructor.id).all()

    result = []
    for course in courses:
        enrollments = db.query(Enrollment).filter(Enrollment.course_id == course.id).all()
        student_count = len(enrollments)
        avg_attendance = (
            sum(e.attendance_percentage for e in enrollments) / student_count
            if student_count else 0.0
        )
        result.append({
            "course_id": course.id,
            "course_code": course.code,
            "course_name": course.name,
            "student_count": student_count,
            "average_attendance_percentage": round(avg_attendance, 1),
        })
    return result


@router.get("/me/schedule", response_model=list[LectureOut])
def get_my_schedule(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """This instructor's full weekly lecture schedule."""
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
    lectures = db.query(Lecture).filter(Lecture.course_id.in_(course_ids)).all()
    return [
        {
            "course_id": l.course_id,
            "course_name": l.course.name,
            "day_of_week": l.day_of_week,
            "start_time": l.start_time,
            "end_time": l.end_time,
            "room": l.room,
        }
        for l in lectures
    ]


@router.get("/me/next-lecture", response_model=LectureOut | None)
def get_next_lecture(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """The soonest upcoming lecture this week, based on the current day/time."""
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
    lectures = db.query(Lecture).filter(Lecture.course_id.in_(course_ids)).all()

    now = datetime.now()
    today = now.weekday()  # Monday=0 ... Sunday=6 in Python
    python_to_stored_day = (today + 1) % 7  # convert to 0=Sunday..6=Saturday

    upcoming = [
        l for l in lectures
        if l.day_of_week == python_to_stored_day and l.start_time >= now.time()
    ]
    upcoming.sort(key=lambda l: l.start_time)

    if not upcoming:
        return None

    l = upcoming[0]
    return {
        "course_id": l.course_id,
        "course_name": l.course.name,
        "day_of_week": l.day_of_week,
        "start_time": l.start_time,
        "end_time": l.end_time,
        "room": l.room,
    }


# ============================================================
# Notifications
# ============================================================

@router.post("/notifications", response_model=NotificationOut)
def send_notification(
    data: NotificationCreate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Send a notification message to a specific student."""
    instructor = _get_instructor(current_user, db)
    notification = Notification(
        student_id=data.student_id,
        instructor_id=instructor.id,
        message=data.message,
    )
    db.add(notification)
    db.commit()
    db.refresh(notification)
    return notification


@router.post("/notifications/broadcast")
def send_notification_to_students(
    data: NotificationBroadcastCreate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Send the same notification to one or more selected students."""
    instructor = _get_instructor(current_user, db)
    for student_id in data.student_ids:
        db.add(Notification(
            student_id=student_id,
            instructor_id=instructor.id,
            message=data.message,
        ))
    db.commit()
    return {"message": f"Notification sent to {len(data.student_ids)} student(s)."}


@router.post("/notifications/course")
def send_notification_to_course(
    data: CourseNotificationCreate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Send the same notification to every student enrolled in a course."""
    instructor = _get_instructor(current_user, db)
    student_ids = [
        row[0] for row in
        db.query(Enrollment.student_id).filter(Enrollment.course_id == data.course_id).distinct().all()
    ]
    for student_id in student_ids:
        db.add(Notification(
            student_id=student_id,
            instructor_id=instructor.id,
            message=data.message,
        ))
    db.commit()
    return {"message": f"Notification sent to {len(student_ids)} student(s) in the course."}


@router.get("/me/students")
def list_my_students(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """List distinct students enrolled in any course this instructor teaches."""
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
    enrollments = db.query(Enrollment).filter(Enrollment.course_id.in_(course_ids)).all()
    seen = {}
    for e in enrollments:
        seen[e.student_id] = e.student.full_name
    return [{"student_id": sid, "student_name": name} for sid, name in seen.items()]


# ============================================================
# Early warning system + top performers
# ============================================================

@router.get("/me/early-warnings")
def get_early_warnings(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """
    List students at risk of failing by attendance (>=7% absence)
    across all courses this instructor teaches.
    """
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
    enrollments = db.query(Enrollment).filter(Enrollment.course_id.in_(course_ids)).all()

    at_risk = [e for e in enrollments if e.attendance_percentage >= 7]
    return {
        "count": len(at_risk),
        "students": [
            {
                "enrollment_id": e.id,
                "student_id": e.student_id,
                "student_name": e.student.full_name,
                "course_name": e.course.name,
                "attendance_percentage": e.attendance_percentage,
            }
            for e in at_risk
        ],
    }


@router.get("/me/top-performers")
def get_top_performers(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Top 3 students per course, ranked by formative + final grade."""
    instructor = _get_instructor(current_user, db)
    courses = db.query(Course).filter(Course.instructor_id == instructor.id).all()

    result = []
    for course in courses:
        enrollments = db.query(Enrollment).filter(Enrollment.course_id == course.id).all()
        graded = [e for e in enrollments if e.formative_grade is not None]
        graded.sort(key=lambda e: e.formative_grade + (e.final_grade or 0), reverse=True)
        top_3 = graded[:3]

        result.append({
            "course_id": course.id,
            "course_name": course.name,
            "top_students": [
                {
                    "student_name": e.student.full_name,
                    "total_grade": e.formative_grade + (e.final_grade or 0),
                }
                for e in top_3
            ],
        })
    return result


# ============================================================
# Office hours
# ============================================================

@router.post("/me/office-hours", response_model=SlotOut)
def add_office_hour_slot(
    data: SlotCreate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Define a recurring weekly availability window."""
    instructor = _get_instructor(current_user, db)
    slot = OfficeHourSlot(instructor_id=instructor.id, **data.model_dump())
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@router.get("/me/office-hours", response_model=list[SlotOut])
def list_my_office_hours(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    instructor = _get_instructor(current_user, db)
    return db.query(OfficeHourSlot).filter(OfficeHourSlot.instructor_id == instructor.id).all()


@router.get("/me/office-hours/bookings", response_model=list[BookingOut])
def list_my_bookings(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """All student bookings across this instructor's office-hour slots."""
    instructor = _get_instructor(current_user, db)
    slot_ids = [s.id for s in db.query(OfficeHourSlot).filter(OfficeHourSlot.instructor_id == instructor.id).all()]
    bookings = db.query(OfficeHourBooking).filter(OfficeHourBooking.slot_id.in_(slot_ids)).all()
    return [
        {
            "id": b.id,
            "student_name": b.student.full_name,
            "day_of_week": b.slot.day_of_week,
            "requested_time": b.requested_time,
            "note": b.note,
            "status": b.status,
        }
        for b in bookings
    ]


@router.put("/me/office-hours/bookings/{booking_id}/confirm", response_model=BookingOut)
def confirm_booking(
    booking_id: int,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    booking = db.query(OfficeHourBooking).filter(OfficeHourBooking.id == booking_id).first()
    if booking is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    booking.status = BookingStatus.CONFIRMED
    db.commit()
    db.refresh(booking)
    return {
        "id": booking.id,
        "student_name": booking.student.full_name,
        "day_of_week": booking.slot.day_of_week,
        "requested_time": booking.requested_time,
        "note": booking.note,
        "status": booking.status,
    }


# ============================================================
# Absence excuses (instructor forwards to admin, doesn't decide %)
# ============================================================

@router.get("/me/excuses", response_model=list[ExcuseOut])
def list_pending_excuses(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """List absence excuses for enrollments in courses this instructor teaches."""
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
    excuses = (
        db.query(AbsenceExcuse)
        .join(Enrollment)
        .filter(Enrollment.course_id.in_(course_ids))
        .all()
    )
    return [
        {
            "id": e.id,
            "student_name": e.enrollment.student.full_name,
            "course_name": e.enrollment.course.name,
            "reason": e.reason,
            "report_path": e.report_path,
            "percentage_to_excuse": e.percentage_to_excuse,
            "status": e.status,
        }
        for e in excuses
    ]


@router.put("/excuses/{excuse_id}/approve")
def approve_excuse(
    excuse_id: int,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Forward this excuse to the admin for a final decision on the percentage."""
    excuse = db.query(AbsenceExcuse).filter(AbsenceExcuse.id == excuse_id).first()
    if excuse is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Excuse not found")
    excuse.status = ExcuseStatus.PENDING_ADMIN
    db.commit()
    return {"message": "Excuse forwarded to admin for final decision."}


@router.put("/excuses/{excuse_id}/reject")
def reject_excuse(
    excuse_id: int,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    excuse = db.query(AbsenceExcuse).filter(AbsenceExcuse.id == excuse_id).first()
    if excuse is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Excuse not found")
    excuse.status = ExcuseStatus.REJECTED
    db.commit()
    return {"message": "Excuse rejected."}


# ============================================================
# Assignments and submissions
# ============================================================

@router.post("/assignments", response_model=AssignmentOut)
def create_assignment(
    data: AssignmentCreate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    assignment = Assignment(**data.model_dump())
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return {
        "id": assignment.id,
        "course_id": assignment.course_id,
        "course_name": assignment.course.name,
        "title": assignment.title,
        "description": assignment.description,
        "deadline": assignment.deadline,
    }


@router.get("/me/assignments", response_model=list[AssignmentOut])
def list_my_assignments(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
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


@router.get("/assignments/{assignment_id}/submissions", response_model=list[SubmissionOut])
def list_submissions(
    assignment_id: int,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    submissions = db.query(Submission).filter(Submission.assignment_id == assignment_id).all()
    return [
        {
            "id": s.id,
            "student_name": s.student.full_name,
            "assignment_title": s.assignment.title,
            "content": s.content,
            "submitted_at": s.submitted_at,
            "grade": s.grade,
            "feedback": s.feedback,
        }
        for s in submissions
    ]


@router.put("/submissions/{submission_id}/grade")
def grade_submission(
    submission_id: int,
    data: GradeSubmission,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    submission = db.query(Submission).filter(Submission.id == submission_id).first()
    if submission is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Submission not found")
    submission.grade = data.grade
    submission.feedback = data.feedback
    db.commit()
    return {"message": "Submission graded."}


# ============================================================
# Make-up class requests
# ============================================================

@router.post("/makeup-requests", response_model=MakeupRequestOut)
def create_makeup_request(
    data: MakeupRequestCreate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """
    Submit a make-up class request. In this simplified version it's
    auto-approved and immediately notifies all enrolled students —
    a real department-approval step can be added later.
    """
    request = MakeupClassRequest(**data.model_dump(), status=MakeupRequestStatus.APPROVED)
    db.add(request)
    db.commit()
    db.refresh(request)

    enrolled_students = (
        db.query(Enrollment.student_id)
        .filter(Enrollment.course_id == data.course_id)
        .distinct()
        .all()
    )
    for (student_id,) in enrolled_students:
        db.add(Notification(
            student_id=student_id,
            instructor_id=None,
            message=(
                f"A make-up class has been added for {request.course.name} on "
                f"{data.requested_date} at {data.start_time.strftime('%H:%M')} in {data.room}."
            ),
        ))
    db.commit()

    return {
        "id": request.id,
        "course_name": request.course.name,
        "requested_date": request.requested_date,
        "start_time": request.start_time,
        "end_time": request.end_time,
        "room": request.room,
        "status": request.status,
    }


@router.get("/me/makeup-requests", response_model=list[MakeupRequestOut])
def list_my_makeup_requests(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
    requests = db.query(MakeupClassRequest).filter(MakeupClassRequest.course_id.in_(course_ids)).all()
    return [
        {
            "id": r.id,
            "course_name": r.course.name,
            "requested_date": r.requested_date,
            "start_time": r.start_time,
            "end_time": r.end_time,
            "room": r.room,
            "status": r.status,
        }
        for r in requests
    ]


# ============================================================
# Course materials
# ============================================================

@router.post("/materials/link", response_model=MaterialOut)
def add_material_link(
    data: MaterialLinkCreate,
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Add an external link (e.g. a video or Drive link) as course material."""
    material = CourseMaterial(
        course_id=data.course_id,
        title=data.title,
        material_type=MaterialType.LINK,
        url_or_path=data.url,
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return {
        "id": material.id,
        "course_id": material.course_id,
        "course_name": material.course.name,
        "title": material.title,
        "material_type": material.material_type,
        "url_or_path": material.url_or_path,
        "uploaded_at": material.uploaded_at,
    }


@router.post("/materials/upload", response_model=MaterialOut)
def upload_material_file(
    course_id: int = Form(...),
    title: str = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """Upload an actual file (PDF/PPT/etc.) as course material."""
    os.makedirs("uploads", exist_ok=True)
    file_path = f"uploads/{course_id}_{file.filename}"
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    material = CourseMaterial(
        course_id=course_id,
        title=title,
        material_type=MaterialType.FILE,
        url_or_path=f"/{file_path}",
    )
    db.add(material)
    db.commit()
    db.refresh(material)
    return {
        "id": material.id,
        "course_id": material.course_id,
        "course_name": material.course.name,
        "title": material.title,
        "material_type": material.material_type,
        "url_or_path": material.url_or_path,
        "uploaded_at": material.uploaded_at,
    }


@router.get("/me/materials", response_model=list[MaterialOut])
def list_my_materials(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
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
# One-click export
# ============================================================

@router.get("/me/export")
def export_grades_and_attendance(
    current_user: User = Depends(require_role(UserRole.INSTRUCTOR)),
    db: Session = Depends(get_db),
):
    """
    Generate a ready-to-print Excel sheet of attendance and grades
    for every student across all courses this instructor teaches.
    """
    instructor = _get_instructor(current_user, db)
    course_ids = [c.id for c in db.query(Course).filter(Course.instructor_id == instructor.id).all()]
    enrollments = db.query(Enrollment).filter(Enrollment.course_id.in_(course_ids)).all()

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Grades & Attendance"
    sheet.append(["Student", "Course", "Semester", "Attendance %", "Formative", "Final", "Status"])

    for e in enrollments:
        sheet.append([
            e.student.full_name,
            e.course.name,
            e.semester,
            e.attendance_percentage,
            e.formative_grade,
            e.final_grade,
            e.status.value,
        ])

    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=grades_and_attendance.xlsx"},
    )
