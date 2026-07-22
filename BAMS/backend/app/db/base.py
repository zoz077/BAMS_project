"""
Base class مشتركة لكل الموديلات (الجداول).
كل موديل (User, Student, Course...) لازم يرث من هاي الكلاس.
"""
from sqlalchemy.orm import declarative_base

Base = declarative_base()
