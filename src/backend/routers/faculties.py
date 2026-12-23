from fastapi import APIRouter, HTTPException, Request, Depends
from database import get_db

router = APIRouter(
    prefix="/faculties",
    tags=["Faculties"]
)

@router.get("")
async def get_faculties(
    university_id: int | None = None,
    conn = Depends(get_db, scope="function")
    ):
    if university_id is None:
        cur = await conn.execute("SELECT * FROM faculties;")
    else:
        cur = await conn.execute("SELECT * FROM faculties WHERE university_id = %s;", (university_id,))
    return await cur.fetchall()

# получить посмотреть 
@router.get("/{faculty_id}")
async def get_faculty(
    faculty_id: int,
    conn = Depends(get_db, scope="function")
    ):
    
    cur = await conn.execute(
        "SELECT * FROM faculties WHERE id = %s;",
        (faculty_id,)
        )
    
    result = await cur.fetchone()
    if result is None :
        raise HTTPException(status_code=404, detail="Faculty not foud")
    
    return result

@router.post("", status_code=201)
async def add_faculty(
    request: Request, 
    conn = Depends(get_db, scope="function")
    ):

    data = await request.json()
    if not isinstance(data, dict):
            raise HTTPException(status_code=400, detail="Expected JSON object")

    name = data.get("name")
    university_id = int(data.get("university_id"))

    if not isinstance(name, str) or not name.strip():
            raise HTTPException(status_code=400, detail="Invalid faculty name")

    cur = await conn.execute(
            """
            INSERT INTO faculties (name, university_id)
            VALUES (%s, %s)
            RETURNING id, name, university_id
            """,
            (name.strip(), university_id)
        )    
    return await cur.fetchone()