from json import JSONDecodeError

from fastapi import APIRouter, HTTPException, Request, Depends
from database import get_db

router = APIRouter(
    prefix="/subjects",
    tags=["Subjects"]
)


@router.get("")
async def get_subjects(
    university_id: int | None = None,
    faculty_id: int | None = None,
    department_id: int | None = None,
    teacher_id: int | None = None,
    conn = Depends(get_db, scope="function")
    ):
    query = """
        SELECT s.id, s.name, s.department_id
        FROM subjects AS s
        JOIN departments AS d ON d.id = s.department_id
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
    if teacher_id is not None:
        query += """
            AND EXISTS (
                SELECT 1 FROM topics AS t
                WHERE t.subject_id = s.id AND t.teacher_id = %s
            )
        """
        params.append(teacher_id)

    query += " ORDER BY s.name, s.id"
    cur = await conn.execute(query, params)
    return await cur.fetchall()


@router.get("/{subject_id}")
async def get_subject(
    subject_id: int,
    conn = Depends(get_db, scope="function")
    ):
    cur = await conn.execute(
        "SELECT * FROM subjects WHERE id = %s;",
        (subject_id,)
        )
    result = await cur.fetchone()
    if result is None:
        raise HTTPException(status_code=404, detail="Subject not found")
    return result


@router.post("", status_code=201)
async def add_subject(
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
    department_id = data.get("department_id")
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 150:
        raise HTTPException(status_code=400, detail="Invalid subject name")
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
        INSERT INTO subjects (name, department_id)
        VALUES (%s, %s)
        ON CONFLICT (department_id, name) DO NOTHING
        RETURNING id, name, department_id
        """,
        (name.strip(), department_id)
        )
    result = await cur.fetchone()
    if result is None:
        raise HTTPException(status_code=409, detail="Subject already exists in this department")
    return result
