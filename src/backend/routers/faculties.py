from fastapi import APIRouter, HTTPException, Request

from database import pool


router = APIRouter(
    prefix="/faculties",
    tags=["Faculties"]
)



@router.get("")
async def get_faculties():
    async with pool.connection() as conn:
        cur = await conn.execute("SELECT * FROM faculties;")
        result = await cur.fetchall()
    return result

# получить посмотреть 
@router.get("/{faculty_id}")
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