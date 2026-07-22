"""
سكربت مؤقت للتأكد فقط ان الاتصال بقاعدة البيانات شغال صح.
ممكن نحذفه بعدين، مو جزء من المشروع النهائي.
"""
from sqlalchemy import text
from app.db.session import engine

try:
    with engine.connect() as connection:
        result = connection.execute(text("SELECT version();"))
        print("الاتصال نجح ✅")
        print(result.fetchone()[0])
except Exception as e:
    print("الاتصال فشل ❌")
    print(e)