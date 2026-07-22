"""
Temporary script to create a test user for login testing.
Run once, then this file can be deleted.
"""
from app.db.session import SessionLocal
from app.core.security import hash_password
from app.models.user import User, UserRole

db = SessionLocal()

test_user = User(
    email="student1@test.com",
    hashed_password=hash_password("test1234"),
    role=UserRole.STUDENT,
    is_active=True,
)

db.add(test_user)
db.commit()
db.close()

print("Test user created ✅")
print("Email: student1@test.com")
print("Password: test1234")