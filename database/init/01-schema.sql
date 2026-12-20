-- Таблица университетов
CREATE TABLE universities (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(300) NOT NULL,
    short_name VARCHAR(50),
    city VARCHAR(100)
);

-- Таблица институтов
CREATE TABLE faculties (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    university_id INT NOT NULL REFERENCES universities(id),
    name VARCHAR(150) NOT NULL,

    UNIQUE (university_id, name)
);

-- Таблица кафедр
CREATE TABLE departments (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    faculty_id INT NOT NULL REFERENCES faculties(id),
    name VARCHAR(150) NOT NULL,

    UNIQUE (faculty_id, name)
);

-- Таблица предметов
CREATE TABLE subjects (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_id INT NOT NULL REFERENCES departments(id),
    name VARCHAR(150) NOT NULL,

    UNIQUE (department_id, name)
);

-- Таблица преподавателей
CREATE TABLE teachers (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    department_id INT NOT NULL REFERENCES departments(id),
    name VARCHAR(150) NOT NULL,
    position VARCHAR(150) NOT NULL,

    UNIQUE (department_id, name)
);

-- Преподватели - предметы (многие ко многим)
CREATE TABLE topics (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    teacher_id INT NOT NULL REFERENCES teachers(id),
    subject_id INT NOT NULL REFERENCES subjects(id),

    UNIQUE (subject_id, teacher_id)
);

-- Роли пользователей
CREATE TABLE roles (
    id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- Таблица пользователей
CREATE TABLE users (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    mail VARCHAR(254) NOT NULL UNIQUE,
    role_id INT NOT NULL REFERENCES roles(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    university VARCHAR(300)
);

-- Таблица постов
CREATE TABLE posts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    author_id BIGINT NOT NULL REFERENCES users(id),
    topic_id BIGINT NOT NULL REFERENCES topics(id),

    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- индексы для постов (по юзерам, по топикам и общий)
CREATE INDEX idx_posts_author_created_at
ON posts (author_id, created_at DESC, id DESC);

CREATE INDEX idx_posts_topic_created_at
ON posts (topic_id, created_at DESC, id DESC);

CREATE INDEX idx_posts_created_at
ON posts (created_at DESC, id DESC);