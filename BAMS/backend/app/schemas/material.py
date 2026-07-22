"""
Schemas for course materials (uploaded files or external links).
"""
from datetime import datetime

from pydantic import BaseModel

from app.models.material import MaterialType


class MaterialLinkCreate(BaseModel):
    course_id: int
    title: str
    url: str


class MaterialOut(BaseModel):
    id: int
    course_id: int
    course_name: str
    title: str
    material_type: MaterialType
    url_or_path: str
    uploaded_at: datetime