from fastapi import FastAPI, Request, Form, Depends
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from pydantic import BaseModel
from typing import List, Optional
import uvicorn

# Создаем FastAPI приложение
app = FastAPI(title="Студенческая платформа", version="1.0.0")

# Настройка базы данных SQLite
DATABASE_URL = "sqlite:///./students.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Модель студента для базы данных
class StudentDB(Base):
    __tablename__ = "students"
    
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    group = Column(String, nullable=False)
    average_grade = Column(Float, nullable=False)
    attendance_percent = Column(Float, nullable=False)
    email = Column(String, nullable=True)

# Создаем таблицы
Base.metadata.create_all(bind=engine)

# Pydantic модель для валидации данных
class StudentCreate(BaseModel):
    full_name: str
    group: str
    average_grade: float
    attendance_percent: float
    email: Optional[str] = None

class StudentResponse(StudentCreate):
    id: int
    
    class Config:
        from_attributes = True

# Зависимость для получения сессии базы данных
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Настройка статических файлов и шаблонов
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Функция для создания тестовых данных
def create_test_data(db: Session):
    # Проверяем, есть ли уже студенты в базе
    if db.query(StudentDB).count() == 0:
        test_students = [
            StudentDB(
                full_name="Иван Иванов",
                group="ИТ-101",
                average_grade=4.8,
                attendance_percent=90.0,
                email="ivan.ivanov@example.com"
            ),
            StudentDB(
                full_name="Мария Петрова",
                group="ИТ-102",
                average_grade=4.2,
                attendance_percent=75.0,
                email="maria.petrova@example.com"
            ),
            StudentDB(
                full_name="Алексей Сидоров",
                group="ИТ-101",
                average_grade=4.9,
                attendance_percent=95.0,
                email="alexey.sidorov@example.com"
            ),
            StudentDB(
                full_name="Анна Кузнецова",
                group="ИТ-103",
                average_grade=3.8,
                attendance_percent=60.0,
                email="anna.kuznetsova@example.com"
            ),
            StudentDB(
                full_name="Дмитрий Смирнов",
                group="ИТ-102",
                average_grade=4.6,
                attendance_percent=85.0,
                email="dmitry.smirnov@example.com"
            )
        ]
        
        db.add_all(test_students)
        db.commit()
        print("Созданы тестовые данные: 5 студентов")

# Главная страница
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request, db: Session = Depends(get_db)):
    # Создаем тестовые данные при первом запуске
    create_test_data(db)
    
    # Получаем всех студентов
    students = db.query(StudentDB).all()
    
    # Определяем хороших студентов и кандидатов на практику
    good_students = []
    practice_candidates = []
    
    for student in students:
        # Хороший студент: средний балл >= 4.5 и посещаемость >= 80%
        is_good_student = student.average_grade >= 4.5 and student.attendance_percent >= 80
        
        if is_good_student:
            good_students.append(student.id)
            # Кандидат на практику: хороший студент с дополнительными критериями
            # (в данном примере все хорошие студенты считаются кандидатами)
            practice_candidates.append(student.id)
    
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "students": students,
            "good_students": good_students,
            "practice_candidates": practice_candidates
        }
    )

# API для получения всех студентов (JSON)
@app.get("/students", response_model=List[StudentResponse])
async def get_students(db: Session = Depends(get_db)):
    students = db.query(StudentDB).all()
    return students

# API для добавления студента (JSON)
@app.post("/students", response_model=StudentResponse)
async def create_student(student: StudentCreate, db: Session = Depends(get_db)):
    db_student = StudentDB(**student.dict())
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return db_student

# Страница добавления студента (форма)
@app.get("/add-student", response_class=HTMLResponse)
async def add_student_form(request: Request):
    return templates.TemplateResponse("add_student.html", {"request": request})

# Обработка формы добавления студента
@app.post("/add-student")
async def add_student(
    request: Request,
    full_name: str = Form(...),
    group: str = Form(...),
    average_grade: float = Form(...),
    attendance_percent: float = Form(...),
    email: str = Form(None),
    db: Session = Depends(get_db)
):
    # Создаем нового студента
    new_student = StudentDB(
        full_name=full_name,
        group=group,
        average_grade=average_grade,
        attendance_percent=attendance_percent,
        email=email
    )
    
    db.add(new_student)
    db.commit()
    
    # Перенаправляем на главную страницу
    return RedirectResponse(url="/", status_code=303)

# Запуск приложения
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)