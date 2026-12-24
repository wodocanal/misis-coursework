from json import JSONDecodeError

from fastapi import APIRouter, HTTPException, Request, Depends
from database import get_db

router = APIRouter(
    prefix="/topics",
    tags=["Topics"]
)


@router.get("")
async def get_topics(
    university_id: int | None = None,
    faculty_id: int | None = None,
    department_id: int | None = None,
    subject_id: int | None = None,
    teacher_id: int | None = None,
    conn = Depends(get_db, scope="function")
    ):
    query = """
        SELECT
            tp.id,
            tp.subject_id,
            s.name AS subject_name,
            tp.teacher_id,
            t.name AS teacher_name,
            t.position
        FROM topics AS tp
        JOIN subjects AS s ON s.id = tp.subject_id
        JOIN teachers AS t ON t.id = tp.teacher_id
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
    if subject_id is not None:
        query += " AND tp.subject_id = %s"
        params.append(subject_id)
    if teacher_id is not None:
        query += " AND tp.teacher_id = %s"
        params.append(teacher_id)

    query += " ORDER BY s.name, t.name, tp.id"
    cur = await conn.execute(query, params)
    return await cur.fetchall()


@router.get("/{topic_id}")
async def get_topic(
    topic_id: int,
    conn = Depends(get_db, scope="function")
    ):
    cur = await conn.execute(
        """
        SELECT
            tp.id,
            tp.subject_id,
            s.name AS subject_name,
            tp.teacher_id,
            t.name AS teacher_name,
            t.position
        FROM topics AS tp
        JOIN subjects AS s ON s.id = tp.subject_id
        JOIN teachers AS t ON t.id = tp.teacher_id
        WHERE tp.id = %s;
        """,
        (topic_id,)
        )
    result = await cur.fetchone()
    if result is None:
        raise HTTPException(status_code=404, detail="Topic not found")
    return result


@router.post("", status_code=201)
async def add_topic(
    request: Request,
    conn = Depends(get_db, scope="function")
    ):
    try:
        data = await request.json()
    except (JSONDecodeError, UnicodeDecodeError):
        raise HTTPException(status_code=400, detail="Invalid JSON")

    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Expected JSON object")

    subject_id = data.get("subject_id")
    teacher_id = data.get("teacher_id")
    if type(subject_id) is not int or subject_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid subject_id")
    if type(teacher_id) is not int or teacher_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid teacher_id")

    cur = await conn.execute(
        "SELECT id FROM subjects WHERE id = %s;",
        (subject_id,)
        )
    if await cur.fetchone() is None:
        raise HTTPException(status_code=404, detail="Subject not found")

    cur = await conn.execute(
        "SELECT id FROM teachers WHERE id = %s;",
        (teacher_id,)
        )
    if await cur.fetchone() is None:
        raise HTTPException(status_code=404, detail="Teacher not found")

    cur = await conn.execute(
        """
        INSERT INTO topics (subject_id, teacher_id)
        VALUES (%s, %s)
        ON CONFLICT (subject_id, teacher_id) DO NOTHING
        RETURNING id, subject_id, teacher_id
        """,
        (subject_id, teacher_id)
        )
    result = await cur.fetchone()
    if result is None:
        raise HTTPException(status_code=409, detail="Topic already exists")
    return result
