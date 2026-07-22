"""
Temporary script to create test users for instructor, admin, and committee roles.
Run once, then this file can be deleted.
"""
from app.db.session import SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole
from app.models.instructor import Instructor

db = SessionLocal()

# Instructor
instructor_user = User(
    email="instructor1@test.com",
    hashed_password=hash_password("test1234"),
    role=UserRole.INSTRUCTOR,
    is_active=True,
)
db.add(instructor_user)
db.commit()
db.refresh(instructor_user)

instructor_profile = Instructor(
    user_id=instructor_user.id,
    full_name="Ahmed Instructor",
    college="Engineering",
    department="Computer Engineering",
)
db.add(instructor_profile)

# Admin (no profile table needed, just a User)
admin_user = User(
    email="admin1@test.com",
    hashed_password=hash_password("test1234"),
    role=UserRole.ADMIN,
    is_active=True,
)
db.add(admin_user)

# Committee (no profile table needed, just a User)
committee_user = User(
    email="committee1@test.com",
    hashed_password=hash_password("test1234"),
    role=UserRole.COMMITTEE,
    is_active=True,
)
db.add(committee_user)

db.commit()
db.close()

print("Test users created ✅")
print("Instructor: instructor1@test.com / test1234")
print("Admin:      admin1@test.com / test1234")
print("Committee:  committee1@test.com / test1234")