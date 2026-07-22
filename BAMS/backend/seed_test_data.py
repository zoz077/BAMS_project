"""
Temporary script to create test data: a student profile + a couple
of enrollments, linked to the existing test user (student1@test.com).
Run once, then this file can be deleted.
"""
from app.db.session import SessionLocal
from app.models.user import User
from app.models.student import Student
from app.models.course import Course
from app.models.enrollment import Enrollment, EnrollmentStatus

db = SessionLocal()

# اربطي البروفايل بالمستخدم التجريبي الموجود مسبقاً
user = db.query(User).filter(User.email == "student1@test.com").first()

student = Student(
    user_id=user.id,
    full_name="Zahraa Test",
    college="Engineering",
    university="Al-Mustansiriyah University",
    stage=4,
    section="A",
    admission_year=2022,
)
db.add(student)
db.commit()
db.refresh(student)

# سوي مادة تجريبية
course = Course(code="CE401", name="Computer Networks", credit_hours=3, stage=4, college="Engineering")
db.add(course)
db.commit()
db.refresh(course)

# سوي تسجيل (enrollment) بحالة ناجح
enrollment = Enrollment(
    student_id=student.id,
    course_id=course.id,
    semester="2026-1",
    attendance_percentage=5.0,
    formative_grade=20.0,
    final_grade=35.0,
    status=EnrollmentStatus.PASSED,
)
db.add(enrollment)
db.commit()
db.close()

print("Test data created ✅")