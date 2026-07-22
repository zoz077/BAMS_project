from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.grade import Grade
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.schemas.grade import GradeCreate, GradeResponse

router = APIRouter(prefix="/grades", tags=["Grades"])

@router.post("/", response_model=GradeResponse, status_code=status.HTTP_201_CREATED)
def add_student_grade(grade_data: GradeCreate, db: Session = Depends(get_db)):
    new_grade = Grade(**grade_data.model_dump())
    db.add(new_grade)
    db.commit()
    db.refresh(new_grade)

    # تحديث السعي الكلي (Formative Grade) من 50 تلقائياً في جدول التسجيل
    # لنفرض أن السعي يجمع درجات الكويزات والميدترم (هنا كمثال نجمع قيم الدرجات الحالية)
    total_formative = db.scalar(
        select(func.sum(Grade.grade_value))
        .where(Grade.student_id == grade_data.student_id, Grade.course_id == grade_data.course_id)
    ) or 0.0

    enrollment = db.scalar(select(Enrollment).where(Enrollment.student_id == grade_data.student_id, Enrollment.course_id == grade_data.course_id))
    if enrollment:
        enrollment.formative_grade = min(total_formative, 50.0) # لا يعبر الـ 50
        
        # شرطك الذكي: إذا السعي أقل من 14 ما يوصل للجنة أصلاً
        if enrollment.formative_grade < 14.0:
            enrollment.status = EnrollmentStatus.INELIGIBLE_FORMATIVE
            
        db.add(enrollment)
        db.commit()

    return new_grade