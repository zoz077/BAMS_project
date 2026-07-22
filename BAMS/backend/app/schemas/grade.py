from pydantic import BaseModel, ConfigDict
from enum import Enum

class AssessmentType(str, Enum):
    QUIZ = "quiz"
    MIDTERM = "midterm"
    ASSIGNMENT = "assignment"
    LAB = "lab"
    PROJECT = "project"

class GradeBase(BaseModel):
    student_id: int
    course_id: int
    grade_value: float
    max_value: float = 10.0
    assessment_type: AssessmentType

class GradeCreate(GradeBase):
    pass

class GradeResponse(GradeBase):
    id: int

    model_config = ConfigDict(from_attributes=True)