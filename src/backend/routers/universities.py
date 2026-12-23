from fastapi import APIRouter, HTTPException, Request, Depends
from database import get_db

router = APIRouter(
    prefix="/universities",
    tags=["Universities"]
)

# получить список университетов
@router.get("")
async def get_universities(
    conn = Depends(get_db, scope="function")
    ):
    cur = await conn.execute("SELECT * FROM universities;")
    return await cur.fetchall()


# конкретный университет
@router.get("/{university_id}")
async def get_university(
    university_id: int, 
    conn = Depends(get_db, scope="function")
    ):
    
    cur = await conn.execute(
        "SELECT * FROM universities WHERE id = %s;",
        (university_id,)
    )
    result = await cur.fetchone()
    if result is None :
        raise HTTPException(status_code=404, detail="University not found")
    return result

# добавить университет
@router.post("", status_code=201)
async def create_university(
    request: Request, 
    conn = Depends(get_db, scope="function")
    ):
    
    data = await request.json()

    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Expected JSON object")

    name = data.get("name")

    if not isinstance(name, str) or not name.strip():
        raise HTTPException(status_code=400, detail="Invalid university name")

    short_name = data.get("short_name")
    city = data.get("city")

    cur = await conn.execute(
        """
        INSERT INTO universities (name, short_name, city)
        VALUES (%s, %s, %s)
        RETURNING id, name, short_name, city
        """,
        (name.strip(), short_name, city)
    )    
    return await cur.fetchone()
