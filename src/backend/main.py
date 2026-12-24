from fastapi import FastAPI, APIRouter 
from fastapi import HTTPException
from fastapi import Request

from contextlib import asynccontextmanager

from database import pool
from routers import universities, faculties, departments, subjects, teachers, topics, auth, posts


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await pool.open(wait=True)
        yield
    finally:
        await pool.close()


app = FastAPI(lifespan=lifespan)

router = APIRouter(prefix="/api/v1")

router.include_router(universities.router)
router.include_router(faculties.router)
router.include_router(departments.router)
router.include_router(subjects.router)
router.include_router(teachers.router)
router.include_router(topics.router)
router.include_router(auth.router)
router.include_router(posts.router)

app.include_router(router)



"""
получить университеты
получить университет
получить кафедры
получить кафедры по университету
получить предметы
получить предметы по университету
получить предметы по кафедре
получить преподов




"""
