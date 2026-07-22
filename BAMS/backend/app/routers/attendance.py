from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.db.session import get_db  # تأكد من مسار جلب الـ DB عندك
from app.models.attendance import Attendance
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.schemas.attendance import AttendanceBulkCreate, AttendanceResponse

router = APIRouter(prefix="/attendance", tags=["Attendance"])

@router.post("/bulk", status_code=status.HTTP_201_CREATED)
def record_bulk_attendance(data: AttendanceBulkCreate, db: Session = Depends(get_db)):
    # 1. حفظ سجلات الحضور الجديدة
    for record in data.records:
        new_attendance = Attendance(
            student_id=record["student_id"],
            course_id=data.course_id,
            date=data.date,
            status=record["status"]
        )
        db.add(new_attendance)
    db.commit()

    # 2. تحديث نسبة الغياب تلقائياً لكل طالب في هذا الكورس لتطبيق الـ Business Logic (14%)
    for record in data.records:
        student_id = record["student_id"]
        
        # حساب إجمالي المحاضرات وإجمالي الغيابات
        total_lectures = db.scalar(select(func.count(Attendance.id)).where(Attendance.student_id == student_id, Attendance.course_id == data.course_id))
        total_absences = db.scalar(select(func.count(Attendance.id)).where(Attendance.student_id == student_id, Attendance.course_id == data.course_id, Attendance.status == "absent"))
        
        abs_percentage = (total_absences / total_lectures * 100) if total_lectures > 0 else 0.0
        
        # جلب سجل التسجيل وتحديث النسبة والحالة
        enrollment = db.scalar(select(Enrollment).where(Enrollment.student_id == student_id, Enrollment.course_id == data.course_id))
        if enrollment:
            enrollment.attendance_percentage = abs_percentage
            if abs_percentage > 14.0:
                enrollment.status = EnrollmentStatus.FAILED_ATTENDANCE
            db.add(enrollment)
            
    db.commit()
    return {"message": "Attendance recorded and percentages updated successfully"}