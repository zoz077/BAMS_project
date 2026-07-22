from app.models.user import User, UserRole
from app.models.student import Student
from app.models.instructor import Instructor
from app.models.course import Course, course_prerequisites
from app.models.enrollment import Enrollment, EnrollmentStatus
from app.models.lecture import Lecture
from app.models.notification import Notification
from app.models.office_hours import OfficeHourSlot, OfficeHourBooking, BookingStatus
from app.models.excuse import AbsenceExcuse, ExcuseStatus
from app.models.assignment import Assignment, Submission
from app.models.makeup_class import MakeupClassRequest, MakeupRequestStatus

from app.models.material import CourseMaterial, MaterialType