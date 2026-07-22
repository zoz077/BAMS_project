"""
Temporary script: link the test instructor to a course and add a lecture.
"""
from datetime import time

from app.db.session import SessionLocal
from app.models.instructor import Instructor
from app.models.course import Course
from app.models.lecture import Lecture

db = SessionLocal()

instructor = db.query(Instructor).filter(Instructor.full_name == "Ahmed Instructor").first()
course = db.query(Course).filter(Course.code == "CE401").first()

course.instructor_id = instructor.id
db.commit()

lecture = Lecture(
    course_id=course.id,
    day_of_week=2,  # Tuesday
    start_time=time(10, 0),
    end_time=time(12, 0),
    room="Room 5",
)
db.add(lecture)
db.commit()
db.close()

print("Instructor linked to course + lecture added ✅")