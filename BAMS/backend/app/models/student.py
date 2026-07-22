"""
Student Model - بروفايل الطالب (البيانات الأكاديمية والشخصية)
تعديل هذي البيانات بعد الإنشاء لازم يمر بموافقة الأدمن (نضيف نظام الطلبات لاحقاً)
"""
from sqlalchemy import String, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)

    full_name: Mapped[str] = mapped_column(String(200), nullable=False)   # الاسم الثلاثي واللقب
    college: Mapped[str] = mapped_column(String(150), nullable=False)
    university: Mapped[str] = mapped_column(String(150), nullable=False)
    stage: Mapped[int] = mapped_column(Integer, nullable=False)           # المرحلة
    section: Mapped[str] = mapped_column(String(10), nullable=False)      # الشعبة
    admission_year: Mapped[int] = mapped_column(Integer, nullable=False)  # سنة القبول
    photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    user: Mapped["User"] = relationship(back_populates="student_profile")