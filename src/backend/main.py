from fastapi import FastAPI
from contextlib import asynccontextmanager

from database import pool
from fastapi import HTTPException


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await pool.open(wait=True)
        yield
    finally:
        await pool.close()



app = FastAPI(lifespan=lifespan)

@app.get("/health")
async def health():
    return {"help": "OK"}

# получить список университетов
@app.get("/universities")
async def get_universities():
    async with pool.connection() as conn:
        cur = await conn.execute("SELECT * FROM universities;")
        result = await cur.fetchall()
    return result

# получить посмотреть 
@app.get("/universities/{university_id}")
async def get_university(university_id: int):
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT * FROM universities WHERE id = %s;",
            (university_id,)
            )
        result = await cur.fetchone()
        if result is None :
            raise HTTPException(status_code=404, detail="University not foud")
    return result


# получить список факультетов у университета
@app.get("/universities/{university_id}/faculties")
async def get_faculties_by_university(university_id: int):
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT * FROM faculties WHERE university_id = %s;",
            (university_id,)
            )
        result = await cur.fetchall()
        if result is None :
            raise HTTPException(status_code=404, detail="University not foud")
    return result

@app.get("/faculties")
async def get_faculties():
    async with pool.connection() as conn:
        cur = await conn.execute("SELECT * FROM faculties;")
        result = await cur.fetchall()
    return result

# получить посмотреть 
@app.get("/faculties/{faculty_id}")
async def get_university(faculty_id: int):
    async with pool.connection() as conn:
        cur = await conn.execute(
            "SELECT * FROM faculties WHERE id = %s;",
            (faculty_id,)
            )
        result = await cur.fetchone()
        if result is None :
            raise HTTPException(status_code=404, detail="University not foud")
    return result

# @app.get("/universities/{university_id}/subjects")
# async def get_subjects()