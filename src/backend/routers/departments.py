from fastapi import APIRouter, HTTPException, Request, Depends
from database import get_db

router = APIRouter(
    prefix="/departments",
    tags=["Departments"]
)

@router.get("")
async def get_departments(
    university_id: int | None = None,
    faculty_id: int | None = None,
    conn = Depends(get_db, scope="function")
    ):
    if university_id is not None and faculty_id is not None:
        cur = await conn.execute("""
        SELECT
            d.id,
            d.name AS department_name,
            f.id AS faculty_id,
            f.name AS faculty_name
        FROM departments AS d
        JOIN faculties AS f
            ON f.id = d.faculty_id
        WHERE f.university_id = %s AND f.id = %s
        ORDER BY f.name, d.name;
        """, (university_id, faculty_id))
    elif university_id is None and faculty_id is None:
        cur = await conn.execute("SELECT * FROM departments;")
    elif faculty_id is None:
        cur = await conn.execute("""
        SELECT
            d.id,
            d.name AS department_name,
            f.id AS faculty_id,
            f.name AS faculty_name
        FROM departments AS d
        JOIN faculties AS f
            ON f.id = d.faculty_id
        WHERE f.university_id = %s
        ORDER BY f.name, d.name;
        """,
        (university_id,)
        )
    else:
        cur = await conn.execute("SELECT * FROM departments WHERE faculty_id = %s;", (faculty_id,))
    return await cur.fetchall()

# получить посмотреть 
@router.get("/{department_id}")
async def get_department(
    department_id: int,
    conn = Depends(get_db, scope="function")
    ):
    
    cur = await conn.execute(
        "SELECT * FROM departments WHERE id = %s;",
        (department_id,)
        )
    
    result = await cur.fetchone()
    if result is None :
        raise HTTPException(status_code=404, detail="Department not foud")
    
    return result

@router.post("", status_code=201)
async def add_department(
    request: Request, 
    conn = Depends(get_db, scope="function")
    ):

    data = await request.json()
    if not isinstance(data, dict):
            raise HTTPException(status_code=400, detail="Expected JSON object")

    name = data.get("name")
    faculty_id = int(data.get("faculty_id"))

    if not isinstance(name, str) or not name.strip():
            raise HTTPException(status_code=400, detail="Invalid department name")

    cur = await conn.execute(
            """
            INSERT INTO departments (name, faculty_id)
            VALUES (%s, %s)
            RETURNING id, name, faculty_id
            """,
            (name.strip(), faculty_id)
        )    
    return await cur.fetchone()
