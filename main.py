
from fastapi import FastAPI, HTTPException, Path, Query, Depends
from pydantic import BaseModel, Field, field_validator, EmailStr, computed_field
from sqlalchemy.orm import Session
from sqlalchemy import func
from database import get_db, engine, Base
from models import StudentTable

app = FastAPI()

# Create database table
Base.metadata.create_all(bind=engine)



#Student validation model
class Student(BaseModel):
    id   : str = Field(...,examples=["S001"])
    name : str = Field(..., min_length=2, max_length=50)
    age  : int = Field(...,gt=0,le=100)
    email: EmailStr
    course: str = Field(...,max_length=30)
    marks : int = Field(...,ge=0, le=100)
    
    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        if not value.replace(" ", "").isalpha():
            raise ValueError("Name must be contain only letter and spaces")
        return value.title()
    
    @computed_field
    @property
    def grade(self) -> str:
        if self.marks >= 90:
            return "A+"
        elif self.marks >= 80:
            return "A"
        elif self.marks >= 70:
            return "B"
        elif self.marks >= 60:
            return "c"
        else:
            return "F"


# Student Update model
class StudentUpdate(BaseModel):

    name    : str | None = Field(default=None, min_length=2, max_length=50)
    age     : int | None = Field(default=None, ge=1, le=100)
    course  : str | None = Field(default=None, min_length=1, max_length=100)
    marks   : int | None = Field(default=None, ge=0, le=100)
    email: EmailStr | None = None
    
    @field_validator("name")
    @classmethod
    def check_name(cls, value):
        if value is not None and not value.replace(" ", "").isalpha():
            raise ValueError("Name must contain only letters and spaces")
        return value.title() if value is not None else value

# Convert database object to response
def student_output(student):
    return {
        "id"    : student.id,
        "name"  : student.name,
        "age"   : student.age,
        "email" : student.email,
        "course": student.course,
        "marks" : student.marks,
        "grade" : Student(
            id      = student.id,
            name    = student.name,
            age     = student.age,
            email   = student.email,
            course  = student.course, 
            marks   = student.marks
        ).grade
    }


@app.get("/")
def root():
    return {"message": "Hello World"}


# GET all students
@app.get("/students")
def get_students(db: Session = Depends(get_db)):
    students = db.query(StudentTable).all()
    
    return [student_output(s) for s in students]


# GET one student
@app.get("/student/{student_id}")
def get_student(
    student_id: str,
    db: Session = Depends(get_db)
):
    if student_id is None:
        raise HTTPException(400, "Please enter student_id")
    
    student = db.query(StudentTable).filter(
        StudentTable.id == student.id
    ).first()
    
    if not student:
        raise HTTPException(404, f"Student with the ID {student_id} not found")
    
    return student_output(student)


# FILTER by name
@app.get("/filter by student_name")
def student_names(
    name: str = Query(None),
    db: Session = Depends(get_db)
):
    if not name:
        raise HTTPException(400, "Student name not found")
    
    students = db.query(StudentTable).filter(
        func.lower(StudentTable.name) == name.lower()
    ).all()
    
    if not students:
        raise HTTPException(404,f"Student name {name} not found in database")
    
    return [student_output(s) for s in students] 


# FILTER by email
@app.get("/filter by email")
def student_email(  
    Email : EmailStr ,
    db : Session = Depends(get_db)
):
    if not Email:
        raise HTTPException(400, "please enter student email")
    
    students = db.query(StudentTable).filter(
        StudentTable.email == Email
    ).all()
    
    if not students:
        raise HTTPException(404,f"Student email {Email} not found in database")
    
    return[student_output(s) for s in students]



# FILTER by course  
@app.get("/filter by course")
def filter_student(
    course: str = Query(None),
    db: Session = Depends(get_db)
):
    if not course:
        raise HTTPException(400,"Please enter student course")
    
    students = db.query(StudentTable).filter(
        StudentTable.course == course
    ).all
    
    if not students:
        raise HTTPException(404, f"student course {course} not found in database")
    
    return [student_output(s) for s in students]

# FILTER by marks
@app.get("/filter by marks")
def student_mark(
    mark: int = Query(None),
    db:Session = Depends (get_db)
):
    if not mark:
        raise HTTPException (400, "Please enter student marks")
    
    students = db.query(StudentTable).filter(
        StudentTable.mark == mark
    ).all
    
    if not students:
        raise HTTPException(404, "student mark not found in database")
    
    return [student_output(s) for s in students]


# SORT students
SORT_FIELDS = ["marks", "age", "name", "email","id"]
SORT_ORDER = ["asc", "desc"]

@app.get("/sort")
def sort_students(
    sort_by: str = Query(None, description="[marks, age, name,email, id]"),
    order: str = Query(None, description="[asc,desc]"),
    db: Session = Depends(get_db)
):
    if sort_by not in SORT_FIELDS:     
        raise HTTPException(400,f"Invalid, choose from {SORT_FIELDS}")
    
    if order not in SORT_ORDER:
        raise HTTPException(400,f"Invalid order, Choose from {SORT_ORDER}")
    
    column = getattr(StudentTable, sort_by)
    
    if order == "desc":
        column = column.desc()
        
    students = db.query(StudentTable).order_by(column).all()
    
    return [student_output(s) for s in students]


# data show in page                   
@app.get("/paginate")
def paginate_student(
    page  :int = Query(1, ge=1, description="which page you want"),
    limit : int = Query (2, ge=1, le=10, description="how many student on one page(1 to 100)"),
    db: Session = Depends(get_db)
):
    skip = (page - 1) * limit

    students = (
        db.query(StudentTable)
        .offset(skip)
        .limit(limit)
        .all()
    )

    return students

# create student
@app.post("/create",status_code=201)
def create_student(
    student : Student,
    db : Session = Depends (get_db)
):
    existing = db.query(StudentTable).filter(
        StudentTable.id == student.id
    ).first()
    
    if existing:
        raise HTTPException (400,"Student ID already exist")
    
    email_exist = db.query(StudentTable).filter(
        StudentTable.email == str (student.email)
    ).first()
    
    if email_exist :
        raise HTTPException (400,"This email is already exist")
    
    new_student = StudentTable(
        id   = student.id,
        name = student.name,
        age  = student.age,
        email= str(student.email),
        course=student.course,
        marks= student.marks
    )
    
    db.add(new_student)
    db.commit()
    db.refresh(new_student)
    
    return{
        "message" : "student created Sucessfully",
        "student" : student_output(new_student)
    }



# UPDATE student
@app.put("/update/{student_id}")
def update_student(
    student_update: StudentUpdate,
    student_id: str = Path(...),
    db: Session = Depends(get_db)
):
    student = db.query(StudentTable).filter(
        StudentTable.id == student_id
    ).first()

    if not student:
        raise HTTPException(404, "student not found in database")

    # Only provided fields will be updated
    updates = student_update.model_dump(exclude_unset=True)

    # Check duplicate email
    if "email" in updates and updates["email"] is not None:
        email_exists = db.query(StudentTable).filter(
            StudentTable.email == str(updates["email"]),
            StudentTable.id != student_id
        ).first()

        if email_exists:
            raise HTTPException(
                400,
                "Email already exists, please enter another email for update"
            )

        updates["email"] = str(updates["email"])

    # Update only provided fields
    for key, value in updates.items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)

    return {
        "message": "Student updated successfully",
        "student": student_output(student)
    }


# DELETE student
@app.delete("/delete/{student_id}")
def delete_student(
    student_id: str = Path(...),
    db: Session = Depends(get_db)
):
    student = db.query(StudentTable).filter(
        StudentTable.id == student_id
    ).first()
    
    if not student:
        raise HTTPException(404, "Student not found in database")
    
    db.delete(student)
    db.commit()
    
    return {
        "message": f"Student '{student_id}' deleted successfully"
    }
