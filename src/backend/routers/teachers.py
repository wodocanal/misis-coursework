from json import JSONDecodeError

from fastapi import APIRouter, HTTPException, Request, Depends
from database import get_db

router = APIRouter(
    prefix="/teachers",
    tags=["Teachers"]
)


@router.get("")
async def get_teachers(
    university_id: int | None = None,
    faculty_id: int | None = None,
    department_id: int | None = None,
    subject_id: int | None = None,
    conn = Depends(get_db, scope="function")
    ):
    query = """
        SELECT t.id, t.name, t.position, t.department_id
        FROM teachers AS t
        JOIN departments AS d ON d.id = t.department_id
        JOIN faculties AS f ON f.id = d.faculty_id
        WHERE TRUE
    """
    params = []

    if university_id is not None:
        query += " AND f.university_id = %s"
        params.append(university_id)
    if faculty_id is not None:
        query += " AND f.id = %s"
        params.append(faculty_id)
    if department_id is not None:
        query += " AND d.id = %s"
        params.append(department_id)
    if subject_id is not None:
        query += """
            AND EXISTS (
                SELECT 1 FROM topics AS tp
                WHERE tp.teacher_id = t.id AND tp.subject_id = %s
            )
        """
        params.append(subject_id)

    query += " ORDER BY t.name, t.id"
    cur = await conn.execute(query, params)
    return await cur.fetchall()


@router.get("/{teacher_id}")
async def get_teacher(
    teacher_id: int,
    conn = Depends(get_db, scope="function")
    ):
    cur = await conn.execute(
        "SELECT * FROM teachers WHERE id = %s;",
        (teacher_id,)
        )
    result = await cur.fetchone()
    if result is None:
        raise HTTPException(status_code=404, detail="Teacher not found")
    return result


@router.post("", status_code=201)
async def add_teacher(
    request: Request,
    conn = Depends(get_db, scope="function")
    ):
    try:
        data = await request.json()
    except (JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON")
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Expected JSON object")

    name = data.get("name")
    position = data.get("position")
    department_id = data.get("department_id")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 150:
        raise HTTPException(status_code=400, detail="Invalid teacher name")
    if not isinstance(position, str) or not position.strip() or len(position.strip()) > 150:
        raise HTTPException(status_code=400, detail="Invalid teacher position")
    if type(department_id) is not int or department_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid department_id")

    cur = await conn.execute(
        "SELECT id FROM departments WHERE id = %s;",
        (department_id,)
        )
    if await cur.fetchone() is None:
        raise HTTPException(status_code=404, detail="Department not found")

    cur = await conn.execute(
        """
        INSERT INTO teachers (name, position, department_id)
        VALUES (%s, %s, %s)
        ON CONFLICT (department_id, name) DO NOTHING
        RETURNING id, name, position, department_id
        """,
        (name.strip(), position.strip(), department_id)
        )
    result = await cur.fetchone()
    if result is None:
        raise HTTPException(status_code=409, detail="Teacher already exists in this department")
    return result
