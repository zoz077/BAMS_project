"""
User Model - الجدول المشترك بين كل الأدوار الأربعة
كل مستخدم بالنظام (طالب/أستاذ/أدمن/لجنة) إله سطر واحد بهذا الجدول
يستخدم للمصادقة (login) وتحديد الصلاحيات (role-based access)
"""
import enum
from datetime import datetime

from sqlalchemy import String, Boolean, DateTime, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.db.base import Base


class UserRole(str, enum.Enum):
    STUDENT = "student"
    INSTRUCTOR = "instructor"
    ADMIN = "admin"
    COMMITTEE = "committee"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # علاقة One-to-One مع بروفايل الطالب أو الأستاذ (حسب الدور)
    student_profile: Mapped["Student"] = relationship(back_populates="user", uselist=False)
    instructor_profile: Mapped["Instructor"] = relationship(back_populates="user", uselist=False)