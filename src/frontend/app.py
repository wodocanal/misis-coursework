import os
import secrets
from pathlib import Path
from collections import Counter
from datetime import datetime, timedelta, timezone

import requests
from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from markdown_it import MarkdownIt
from markupsafe import Markup

app = Flask(__name__)


def ui_key():
    if os.getenv("SECRET_KEY"):
        return os.environ["SECRET_KEY"]
    key = Path("/state/ui.key")
    if not key.exists():
        key.write_text(secrets.token_hex(32))
    return key.read_text()


app.config.update(
    SECRET_KEY=ui_key(),
    SESSION_COOKIE_NAME="studbase_ui",
    SESSION_COOKIE_SAMESITE="Lax",
    TEMPLATES_AUTO_RELOAD=True,
    MAX_CONTENT_LENGTH=256 * 1024,
)
API = os.environ["API_URL"]
markdown = MarkdownIt("commonmark", {"html": False}).enable("table").disable("image")


@app.template_filter()
def md(text):
    return Markup(markdown.render(text))


@app.template_filter()
def plural(n, forms):
    index = 2
    if not 11 <= n % 100 <= 14:
        if n % 10 == 1:
            index = 0
        elif 2 <= n % 10 <= 4:
            index = 1
    return f"{n} {forms[index]}"


@app.template_filter()
def short_date(value):
    dt = datetime.fromisoformat(value).astimezone(timezone(timedelta(hours=3)))
    return dt.strftime("%d.%m.%Y · %H:%M")


app.add_template_filter(short_date, "date")


def api(path, data=None, **params):
    token = request.cookies.get("session")
    response = requests.request(
        "GET" if data is None else "POST", API + path,
        cookies={"session": token} if token else {},
        params=params, json=data, timeout=8, allow_redirects=False
    )
    if "Set-Cookie" in response.headers:
        g.auth_cookie = response.headers["Set-Cookie"]
    response.raise_for_status()
    return response.json() if response.content else None


@app.before_request
def prepare():
    if request.endpoint == "static":
        return
    if request.method == "POST":
        if not session.get("csrf_token") or request.form.get("csrf_token") != session["csrf_token"]:
            abort(403)
    elif "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)

    g.bookmarks = set(session.get("bookmarks", []))
    g.user = None
    if request.cookies.get("session") and request.endpoint not in ("preview", "bookmark", "logout"):
        try:
            user = api("/auth/me")
            g.user = dict(user, name=user["full_name"])
        except requests.HTTPError as error:
            if error.response.status_code != 401:
                raise
    if request.endpoint in ("new_post", "new_topic") and not g.user:
        return redirect(url_for("login", next=request.full_path.rstrip("?")))


@app.after_request
def finish(response):
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    if g.get("auth_cookie"):
        response.headers.add("Set-Cookie", g.auth_cookie)
    return response


@app.errorhandler(requests.RequestException)
def unavailable(error):
    return render_template("error.html", heading="Не удалось получить данные",
                           description="Проверьте доступность API и повторите запрос."), 502


@app.errorhandler(403)
@app.errorhandler(404)
def page_error(error):
    title = "Страница не найдена" if error.code == 404 else "Обновите страницу и повторите действие"
    return render_template("error.html", heading=title), error.code


def local_path(value):
    if value and value.startswith("/") and not value.startswith("//") and "\\" not in value:
        if all(ord(c) >= 32 for c in value):
            return value
    return "/"


@app.route("/login", endpoint="login", methods=["GET", "POST"])
@app.route("/register", endpoint="register", methods=["GET", "POST"])
def authenticate():
    register = request.path == "/register"
    target = local_path(request.values.get("next"))
    if request.method == "POST":
        fields = ["username", "password"]
        if register:
            fields += ["full_name", "mail", "university"]
        try:
            api("/auth" + request.path, {key: request.form.get(key, "") for key in fields})
            return redirect(target)
        except requests.HTTPError as error:
            messages = {
                "Invalid username or password": "Неверный логин или пароль.",
                "Invalid username": "Укажите логин длиной от 4 до 32 символов.",
                "Invalid email": "Проверьте адрес почты.",
                "Invalid full name": "Укажите ФИО.",
                "Invalid password": "Пароль должен содержать от 8 до 20 символов, буквы и цифры.",
                "Username or email already taken": "Логин или почта уже заняты.",
            }
            if error.response.status_code >= 500:
                raise
            flash(messages.get(error.response.json().get("detail"), "Проверьте введённые данные."))
    return render_template("auth.html", register=register, next_url=target)


@app.post("/logout")
def logout():
    api("/auth/logout", {})
    return redirect("/")


# FastAPI отдаёт до 100 записей за запрос. Для поиска и счётчиков нужны все страницы.
def posts(**filters):
    offset = 0
    while True:
        batch = api("/posts", limit=100, offset=offset, **filters)
        for row in batch:
            yield dict(row, subject=row["subject_name"], teacher=row["teacher_name"],
                       user_id=row["author_id"], author=row["username"])
        if len(batch) < 100:
            return
        offset += len(batch)


def directory(counts, **filters):
    for row in api("/topics", **filters):
        yield dict(row, subject=row["subject_name"], teacher=row["teacher_name"],
                   post_count=counts[row["id"]])


def listing(template, rows, **context):
    sort = "old" if request.args.get("sort") == "old" else "new"
    if sort == "old":
        rows.reverse()
    return render_template(template, posts=rows, sort=sort, **context)


@app.get("/")
def feed():
    q = request.args.get("q", "").strip()
    selected = request.args.get("subject", type=int)
    rows = [p for p in posts() if q.casefold() in " ".join(
        p[k] for k in ("title", "content", "teacher", "subject", "username")).casefold()]
    counts = Counter(p["subject_id"] for p in rows)
    subjects = [dict(s, post_count=counts[s["id"]]) for s in api("/subjects")]
    subject = next((s for s in subjects if s["id"] == selected), None)
    if subject:
        rows = [p for p in rows if p["subject_id"] == selected]
    return listing("feed.html", rows, active="feed", subjects=subjects, selected_subject=subject, q=q)


@app.get("/topics")
def topics():
    q = request.args.get("q", "").strip()
    fields = []
    filters = {}
    for key, path, label, placeholder in [
        ("university", "/universities", "Вуз", "Все вузы"),
        ("faculty", "/faculties", "Факультет", "Все факультеты"),
        ("department", "/departments", "Кафедра", "Все кафедры"),
        ("subject", "/subjects", "Предмет", "Все предметы"),
    ]:
        options = api(path, **filters)
        value = request.args.get(key, type=int)
        if any(row["id"] == value for row in options):
            filters[key + "_id"] = value
        fields.append((key, label, placeholder, options, filters.get(key + "_id")))

    counts = Counter(p["topic_id"] for p in posts(subject_id=filters.get("subject_id")))
    items = list(directory(counts, **filters))
    # Преподаватель может вести предмет другой кафедры. Берём связи из топиков.
    teachers = {t["teacher_id"]: t["teacher"] for t in items}
    teacher = request.args.get("teacher", type=int)
    if teacher not in teachers:
        teacher = None
    options = sorted((dict(id=k, name=v) for k, v in teachers.items()),
                     key=lambda row: row["name"].casefold())
    fields.append(("teacher", "Преподаватель", "Все преподаватели", options, teacher))

    items = [t for t in items if (teacher is None or t["teacher_id"] == teacher)
             and q.casefold() in (t["subject"] + " " + t["teacher"]).casefold()]
    return render_template("topics.html", topics=items, active="topics", q=q,
                           fields=fields, filtered=bool(filters or teacher or q))


@app.get("/topics/<int:topic_id>")
def topic(topic_id):
    try:
        subject = api(f"/topics/{topic_id}")["subject_id"]
    except requests.HTTPError as error:
        if error.response.status_code == 404:
            abort(404)
        raise
    rows = list(posts(subject_id=subject))
    related = list(directory(Counter(p["topic_id"] for p in rows), subject_id=subject))
    current = next((t for t in related if t["id"] == topic_id), None)
    if not current:
        abort(404)
    return listing("feed.html", [p for p in rows if p["topic_id"] == topic_id],
                   active="topic", topic=current, related_topics=related)


@app.get("/posts/<int:post_id>")
def post_detail(post_id):
    item = next((p for p in posts() if p["id"] == post_id), None)
    if not item:
        abort(404)
    return render_template("post_detail.html", item=item, active="feed")


@app.get("/profile/<int:user_id>")
def profile(user_id):
    rows = list(posts(author_id=user_id))
    if g.user and g.user["id"] == user_id:
        user = g.user
    elif rows:
        user = dict(id=user_id, name=rows[0]["username"], username=rows[0]["username"])
    else:
        abort(404)
    return listing("profile.html", rows, user=user, active="profile")


@app.get("/bookmarks")
def bookmarks():
    rows = [p for p in posts() if p["id"] in g.bookmarks] if g.bookmarks else []
    return listing("bookmarks.html", rows, active="bookmarks")


@app.post("/bookmarks/<int:post_id>")
def bookmark(post_id):
    saved = request.form.get("save") == "1"
    if saved:
        if len(g.bookmarks) >= 100:
            abort(413)
        g.bookmarks.add(post_id)
    else:
        g.bookmarks.discard(post_id)
    session["bookmarks"] = sorted(g.bookmarks)
    session.permanent = True
    if request.accept_mimetypes.best == "application/json":
        return {"saved": saved}
    return redirect(local_path(request.form.get("next")))


@app.post("/preview")
def preview():
    return md(request.form.get("content", ""))


@app.route("/posts/new", methods=["GET", "POST"])
def new_post():
    selected = request.values.get("topic_id", type=int)
    if request.method == "POST":
        selected = request.form.get("topic_id", type=int)
        try:
            post = api("/posts", dict(topic_id=selected, title=request.form.get("title"),
                                      content=request.form.get("content")))
            return redirect(url_for("post_detail", post_id=post["id"]))
        except requests.HTTPError as error:
            if error.response.status_code >= 500:
                raise
            flash("Проверьте топик, заголовок и текст записи.")
    return render_template("post_form.html", topics=list(directory(Counter())),
                           selected=selected, active="new")


@app.route("/topics/new", methods=["GET", "POST"])
def new_topic():
    if request.method == "POST":
        try:
            item = api("/topics", {k: request.form.get(k, type=int)
                                   for k in ("subject_id", "teacher_id")})
            return redirect(url_for("topic", topic_id=item["id"]))
        except requests.HTTPError as error:
            if error.response.status_code >= 500:
                raise
            flash("Такой топик уже есть." if error.response.status_code == 409
                  else "Проверьте предмет и преподавателя.")
    return render_template("topic_form.html", subjects=api("/subjects"),
                           teachers=api("/teachers"), active="new")
