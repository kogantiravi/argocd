from typing import Generator, List, Optional
from fastapi import Depends, FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy import Column, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

# 1. Database Setup (MySQL -> `app` database)
DATABASE_URL = "mysql+pymysql://admin:ChangeMeAdminPass123!@mysql-0.mysql-headless:3306/app"

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# 2. SQLAlchemy ORM Model (Database Table)
class StudentModel(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    age = Column(Integer, nullable=False)
    major = Column(String(100), nullable=True)


# Creates the `students` table in `app` if it does not exist
Base.metadata.create_all(bind=engine)


# 3. Pydantic Schemas (Request & Response Validation)
class StudentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr
    age: int = Field(..., ge=5, le=120)
    major: Optional[str] = Field(default=None, max_length=100)


class StudentCreate(StudentBase):
    pass


class StudentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    age: Optional[int] = Field(default=None, ge=5, le=120)
    major: Optional[str] = Field(default=None, max_length=100)


class StudentResponse(StudentBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# 4. Dependency for DB Session
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# 5. FastAPI App & CRUD Endpoints
app = FastAPI(title="Student CRUD API (MySQL - app)", version="1.0.0")


@app.post(
    "/students", response_model=StudentResponse, status_code=status.HTTP_201_CREATED
)
def create_student(student: StudentCreate, db: Session = Depends(get_db)):
    existing = db.query(StudentModel).filter(StudentModel.email == student.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A student with this email already exists.",
        )

    db_student = StudentModel(**student.model_dump())
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student


@app.get("/students", response_model=List[StudentResponse])
def list_students(
    skip: int = 0, limit: int = 100, db: Session = Depends(get_db)
):
    return db.query(StudentModel).offset(skip).limit(limit).all()


@app.get("/students/{student_id}", response_model=StudentResponse)
def get_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(StudentModel).filter(StudentModel.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student not found."
        )
    return student


@app.patch("/students/{student_id}", response_model=StudentResponse)
def update_student(
    student_id: int, updates: StudentUpdate, db: Session = Depends(get_db)
):
    student = db.query(StudentModel).filter(StudentModel.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student not found."
        )

    update_data = updates.model_dump(exclude_unset=True)

    if "email" in update_data and update_data["email"] != student.email:
        email_taken = (
            db.query(StudentModel)
            .filter(
                StudentModel.email == update_data["email"],
                StudentModel.id != student_id,
            )
            .first()
        )
        if email_taken:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Another student already uses this email.",
            )

    for key, value in update_data.items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)
    return student


@app.delete("/students/{student_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(StudentModel).filter(StudentModel.id == student_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Student not found."
        )

    db.delete(student)
    db.commit()
    return None
