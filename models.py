
from sqlalchemy import Column, String, Integer
from database import Base
from pydantic import BaseModel, ConfigDict


class StudentTable(Base):

    __tablename__ = "students"

    id     = Column(String(20), primary_key=True, index=True)
    name   = Column(String(100), nullable=False)
    age    = Column(Integer, nullable=False)
    email  = Column(String(150), nullable=False, unique=True)
    course = Column(String(100), nullable=False)
    marks  = Column(Integer, nullable=False)


class StudentResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    age: int
    email: str    
    course: str
    marks: int

    @property
    def grade(self):
        if self.marks >= 90:
            return "A+"
        elif self.marks >= 80:
            return "A"
        elif self.marks >= 70:
            return "B"
        elif self.marks >= 60:
            return "C"
        else:
            return "F"
