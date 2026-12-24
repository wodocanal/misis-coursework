from fastapi import APIRouter, HTTPException, Request, Depends, Query
from psycopg.errors import ForeignKeyViolation

from database import get_db
from routers.auth import get_current_user, read_data


router = APIRouter(
    prefix="/posts",
    tags=["Posts"]
)


@router.get("")
async def get_posts(
    topic_id: int | None = None,
    author_id: int | None = None,
    subject_id: int | None = None,
    teacher_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    conn = Depends(get_db, scope="function")
):
    query = """
        SELECT p.id, p.title, p.content, p.created_at,
               p.author_id, u.username, p.topic_id,
               tp.subject_id, s.name AS subject_name,
               tp.teacher_id, t.name AS teacher_name
        FROM posts AS p
        JOIN users AS u ON u.id = p.author_id
        JOIN topics AS tp ON tp.id = p.topic_id
        JOIN subjects AS s ON s.id = tp.subject_id
        JOIN teachers AS t ON t.id = tp.teacher_id
        WHERE TRUE
    """
    params = []

    if topic_id is not None:
        query += " AND p.topic_id = %s"
        params.append(topic_id)
    if author_id is not None:
        query += " AND p.author_id = %s"
        params.append(author_id)
    if subject_id is not None:
        query += " AND tp.subject_id = %s"
        params.append(subject_id)
    if teacher_id is not None:
        query += " AND tp.teacher_id = %s"
        params.append(teacher_id)

    query += " ORDER BY p.created_at DESC, p.id DESC LIMIT %s OFFSET %s"
    params.extend([limit, offset])
    cur = await conn.execute(query, params)
    return await cur.fetchall()


@router.post("", status_code=201)
async def create_post(
    request: Request,
    user = Depends(get_current_user, scope="function"),
    conn = Depends(get_db, scope="function")
):
    data = await read_data(request)
    topic_id = data.get("topic_id")
    title = data.get("title")
    content = data.get("content")

    if type(topic_id) is not int or not 1 <= topic_id <= 2**63 - 1:
        raise HTTPException(400, "Invalid topic_id")
    if not isinstance(title, str) or not title.strip() or len(title) > 255 or "\x00" in title:
        raise HTTPException(400, "Invalid title")
    if not isinstance(content, str) or not content.strip() or "\x00" in content:
        raise HTTPException(400, "Invalid content")

    try:
        cur = await conn.execute(
            """
            INSERT INTO posts (author_id, topic_id, title, content)
            VALUES (%s, %s, %s, %s)
            RETURNING id, author_id, topic_id, title, content, created_at
            """,
            (user["id"], topic_id, title.strip(), content)
        )
    except ForeignKeyViolation as error:
        if error.diag.column_name == "author_id" or error.diag.constraint_name == "posts_author_id_fkey":
            raise HTTPException(401, "Invalid session")
        raise HTTPException(404, "Topic not found")

    return await cur.fetchone()
