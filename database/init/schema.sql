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

CREATE TABLE teachers_subjects (
    teacher_id INT NOT NULL REFERENCES teachers(id),
    subject_id INT NOT NULL REFERENCES subjects(id),

    PRIMARY KEY (teacher_id, subject_id)
);