from fastapi import APIRouter, HTTPException, Request

from database import pool


router = APIRouter(
    prefix="/universities",
    tags=["Universities"]
)


# получить список университетов
@router.get("")
async def get_universities():
    async with pool.connection() as conn:
        cur = await conn.execute("SELECT * FROM universities;")
        result = await cur.fetchall()
    return result


# получить посмотреть 
@router.get("/{university_id}")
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


@router.post("", status_code=201)
async def create_university(request: Request):
    data = await request.json()

    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Expected JSON object")

    name = data.get("name")

    if not isinstance(name, str) or not name.strip():
        raise HTTPException(status_code=400, detail="Invalid university name")

    short_name = data.get("short_name")
    city = data.get("city")

    async with pool.connection() as conn:
        cur = await conn.execute(
            """
            INSERT INTO universities (name, short_name, city)
            VALUES (%s, %s, %s)
            RETURNING id, name, short_name, city
            """,
            (name.strip(), short_name, city)
        )
        result = await cur.fetchone()
    
    return result
