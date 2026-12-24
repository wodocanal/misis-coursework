import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from email_validator import validate_email, EmailNotValidError
from fastapi import APIRouter, HTTPException, Request, Response, Depends
from psycopg.errors import UniqueViolation
from starlette.concurrency import run_in_threadpool

from database import get_db


ph = PasswordHasher()
SESSION_SECONDS = 7 * 24 * 60 * 60

router = APIRouter(
    prefix="/auth",
    tags=["Auth"]
)


def validate_mail(mail):
    if not isinstance(mail, str):
        raise HTTPException(400, "Invalid email")

    try:
        result = validate_email(mail, check_deliverability=False)
        return result.normalized
    except EmailNotValidError:
        raise HTTPException(400, "Invalid email")


async def read_data(request: Request):
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise HTTPException(415, "Expected application/json")

    try:
        data = await request.json()
    except ValueError:
        raise HTTPException(400, "Invalid JSON")

    if not isinstance(data, dict):
        raise HTTPException(400, "Expected JSON object")
    return data


def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


async def create_session(conn, user_id, request: Request, response: Response):
    token = secrets.token_urlsafe(32)
    await conn.execute(
        """
        INSERT INTO sessions (token_hash, user_id, expires_at)
        VALUES (%s, %s, NOW() + %s * INTERVAL '1 second')
        """,
        (hash_token(token), user_id, SESSION_SECONDS)
    )
    response.set_cookie(
        key="session",
        value=token,
        max_age=SESSION_SECONDS,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/"
    )


async def get_current_user(
    request: Request,
    conn = Depends(get_db, scope="function")
):
    token = request.cookies.get("session")
    if not token:
        raise HTTPException(401, "Not authenticated")

    cur = await conn.execute(
        """
        SELECT u.id, u.username, u.full_name, u.mail, u.university, u.created_at
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token_hash = %s AND s.expires_at > NOW()
        """,
        (hash_token(token),)
    )
    user = await cur.fetchone()
    if user is None:
        raise HTTPException(401, "Invalid or expired session")
    return user


@router.post("/register", status_code=201)
async def register(
    request: Request,
    response: Response,
    conn = Depends(get_db, scope="function")
):
    data = await read_data(request)
    username = data.get("username")
    full_name = data.get("full_name")
    mail = validate_mail(data.get("mail"))
    password = data.get("password")
    university = data.get("university", "")

    if not isinstance(username, str) or not username.strip() or not 4 <= len(username) <= 32:
        raise HTTPException(400, "Invalid username")

    if not isinstance(full_name, str) or not full_name.strip() or len(full_name) > 150:
        raise HTTPException(400, "Invalid full name")

    if university is not None and (not isinstance(university, str) or len(university) > 300):
        raise HTTPException(400, "Invalid university")

    if not (
        isinstance(password, str)
        and 8 <= len(password) <= 20
        and any(i.isalpha() for i in password)
        and any(i.isdigit() for i in password)
    ):
        raise HTTPException(400, "Invalid password")

    password_hash = await run_in_threadpool(ph.hash, password)

    try:
        cur = await conn.execute(
            """
            INSERT INTO users (
                username, full_name, mail,
                password_hash, role_id, university
            )
            SELECT %s, %s, %s, %s, id, %s
            FROM roles
            WHERE name = 'student'
            RETURNING id, username, full_name, mail, university, created_at
            """,
            (username, full_name, mail, password_hash, university)
        )
    except UniqueViolation:
        raise HTTPException(409, "Username or email already taken")

    user = await cur.fetchone()
    if user is None:
        raise HTTPException(500, "Student role is missing")

    await create_session(conn, user["id"], request, response)
    return user


@router.post("/login")
async def login(
    request: Request,
    response: Response,
    conn = Depends(get_db, scope="function")
):
    data = await read_data(request)
    username = data.get("username")
    password = data.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        raise HTTPException(400, "Expected username and password")

    cur = await conn.execute(
        """
        SELECT id, username, full_name, mail, university, created_at, password_hash
        FROM users
        WHERE username = %s
        """,
        (username,)
    )
    user = await cur.fetchone()
    if user is None:
        raise HTTPException(401, "Invalid username or password")

    try:
        await run_in_threadpool(ph.verify, user.pop("password_hash"), password)
    except (VerificationError, InvalidHashError):
        raise HTTPException(401, "Invalid username or password")

    await create_session(conn, user["id"], request, response)
    return user


@router.get("/me")
async def me(user = Depends(get_current_user, scope="function")):
    return user


@router.post("/logout", status_code=204)
async def logout(
    request: Request,
    response: Response,
    conn = Depends(get_db, scope="function")
):
    token = request.cookies.get("session")
    if token:
        await conn.execute(
            "DELETE FROM sessions WHERE token_hash = %s",
            (hash_token(token),)
        )
    response.delete_cookie("session", path="/")
