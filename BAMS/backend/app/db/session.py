"""
إعداد الاتصال بقاعدة البيانات PostgreSQL عبر SQLAlchemy.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

# محرك الاتصال بالداتابيس
engine = create_engine(settings.DATABASE_URL)

# كل session يمثل محادثة واحدة وي الداتابيس (تفتح وتسكر لكل request)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """
    Dependency تستخدم بكل endpoint يحتاج وصول للداتابيس.
    تفتح session وتسكرها تلقائي بعد ما تخلص العملية.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
