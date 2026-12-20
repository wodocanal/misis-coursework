-- Вымышленный набор для разработки. Требуются 01-schema.sql и 02-roles.sql.
-- Все имена демонстрационные, адреса используют зарезервированный домен.
BEGIN;
SET LOCAL TIME ZONE 'UTC';

-- В universities нет UNIQUE. Не допускаем параллельной вставки двух копий.
LOCK TABLE universities IN SHARE ROW EXCLUSIVE MODE;

-- Сохраняем только топики этого набора, чтобы не затронуть чужие курсы.
CREATE TEMP TABLE demo_topics (
    subject TEXT NOT NULL,
    topic_id BIGINT PRIMARY KEY
) ON COMMIT DROP;
DO $seed$
DECLARE
    uni_id INT;
    fac_id INT;
    dep_id INT;
    prof_id INT;
    course_id INT;
    item RECORD;
    uni_name CONSTANT TEXT := 'Академия Лунного Архипелага';
BEGIN
    IF NOT EXISTS (SELECT FROM roles WHERE name = 'student') THEN
        RAISE EXCEPTION 'Нет роли student. Сначала примените database/init/02-roles.sql';
    END IF;

    -- При нескольких совпадениях нельзя однозначно выбрать родительскую запись.
    SELECT (SELECT id FROM universities
            WHERE name = uni_name AND city = 'Облакоград')
    INTO uni_id;

    IF uni_id IS NULL THEN
        INSERT INTO universities (name, short_name, city)
        VALUES (uni_name, 'АЛА-Демо', 'Облакоград')
        RETURNING id INTO uni_id;
    END IF;

    -- NULL в subject оставляет преподавателя без предмета.
    FOR item IN
        SELECT * FROM (VALUES
            ('Институт цифровых островов', 'Кафедра сетей Архипелага',
             'Базы данных', 'Наставник Орбита-01', 'И. о. заведующего кафедрой'),
            ('Институт цифровых островов', 'Кафедра сетей Архипелага',
             'Базы данных', 'Наставник Орбита-02', 'Заместитель заведующего кафедрой'),
            ('Институт цифровых островов', 'Кафедра сетей Архипелага',
             'Компьютерные сети', 'Наставник Орбита-02', 'Заместитель заведующего кафедрой'),
            ('Институт цифровых островов', 'Кафедра сетей Архипелага',
             'Компьютерные сети', 'Наставник Орбита-03', 'Профессор'),
            ('Институт цифровых островов', 'Кафедра сетей Архипелага',
             'Информационные системы', 'Наставник Орбита-04', 'Профессор'),
            ('Институт цифровых островов', 'Кафедра сетей Архипелага',
             'Информационные системы', 'Наставник Орбита-01', 'И. о. заведующего кафедрой'),
            ('Институт цифровых островов', 'Кафедра небесных автоматов',
             'Теория управления', 'Наставник Орбита-05', 'Доцент'),
            ('Институт цифровых островов', 'Кафедра небесных автоматов',
             'Моделирование систем', 'Наставник Орбита-05', 'Доцент'),
            ('Институт звёздных наук', 'Кафедра лунных лабораторий',
             'Общая физика', 'Наставник Орбита-06', 'Доцент'),
            ('Институт звёздных наук', 'Кафедра лунных лабораторий',
             'Общая физика', 'Наставник Орбита-07', 'Доцент'),
            ('Институт звёздных наук', 'Кафедра лунных лабораторий',
             'Электричество и магнетизм', 'Наставник Орбита-07', 'Доцент'),
            ('Институт звёздных наук', 'Кафедра лунных лабораторий',
             'Оптика', 'Наставник Орбита-08', 'Доцент'),
            ('Институт звёздных наук', 'Кафедра лунных лабораторий',
             NULL, 'Наставник Орбита-09', 'Профессор'),
            ('Институт звёздных наук', 'Кафедра числовых созвездий',
             'Математический анализ', 'Наставник Орбита-10', 'Доцент'),
            ('Институт звёздных наук', 'Кафедра числовых созвездий',
             'Линейная алгебра', 'Наставник Орбита-10', 'Доцент'),
            ('Институт звёздных наук', 'Кафедра числовых созвездий',
             'Теория вероятностей', 'Наставник Орбита-11', 'Доцент')
        ) AS data(faculty, department, subject, teacher, job_title)
    LOOP
        -- Ищем ID по ключам из схемы, чтобы не зависеть от порядка вставки.
        SELECT id INTO fac_id FROM faculties
        WHERE university_id = uni_id AND name = item.faculty;
        IF NOT FOUND THEN
            INSERT INTO faculties (university_id, name)
            VALUES (uni_id, item.faculty) RETURNING id INTO fac_id;
        END IF;

        SELECT id INTO dep_id FROM departments
        WHERE faculty_id = fac_id AND name = item.department;
        IF NOT FOUND THEN
            INSERT INTO departments (faculty_id, name)
            VALUES (fac_id, item.department) RETURNING id INTO dep_id;
        END IF;

        IF item.subject IS NOT NULL THEN
            SELECT id INTO course_id FROM subjects
            WHERE department_id = dep_id AND name = item.subject;
            IF NOT FOUND THEN
                INSERT INTO subjects (department_id, name)
                VALUES (dep_id, item.subject) RETURNING id INTO course_id;
            END IF;
        END IF;

        IF item.teacher IS NOT NULL THEN
            SELECT id INTO prof_id FROM teachers
            WHERE department_id = dep_id AND name = item.teacher;
            IF NOT FOUND THEN
                INSERT INTO teachers (department_id, name, position)
                VALUES (dep_id, item.teacher, item.job_title) RETURNING id INTO prof_id;
            END IF;
        END IF;

        IF item.teacher IS NOT NULL AND item.subject IS NOT NULL THEN
            INSERT INTO topics (teacher_id, subject_id)
            VALUES (prof_id, course_id)
            ON CONFLICT (subject_id, teacher_id) DO NOTHING;

            INSERT INTO demo_topics (subject, topic_id)
            SELECT item.subject, id FROM topics
            WHERE teacher_id = prof_id AND subject_id = course_id;
        END IF;
    END LOOP;
END;
$seed$;

-- Вымышленные аккаунты. Случайные пароли не сохранялись, вход не предусмотрен.
-- Все получают обычную роль. Последний пользователь остаётся без публикаций.

CREATE TEMP TABLE demo_users ON COMMIT DROP AS
SELECT n, 'orbit_' || nick AS username, nick || '@example.invalid' AS mail, full_name, hash
FROM (VALUES
    (1, 'cadet01', 'Курсант Комета-01', '$argon2id$v=19$m=65536,t=3,p=4$sTWfQYKOvD08kj7JcjmvFg$PSUXp50J7SOtxL3d53KHIcuwDNml+TRfT9Q+tLRjKB4'),
    (2, 'cadet02', 'Курсант Комета-02', '$argon2id$v=19$m=65536,t=3,p=4$xwaIlKakp+679eqHDFFHHA$LqoR7NaasolFeI9BpN6mY/rOF6QC+gqn0cyIBSzyMyg'),
    (3, 'cadet03', 'Курсант Комета-03', '$argon2id$v=19$m=65536,t=3,p=4$q9aFyKze+G/YOT+C7amtLQ$B3uFsfRR/Lgk/tZq+nMR67VjpkP+41/IPLx55RRCoCo'),
    (4, 'cadet04', 'Курсант Комета-04', '$argon2id$v=19$m=65536,t=3,p=4$dG4hArdF+7rNdcrOdcxXWg$9H5Ft2WVhbcLEnDJ3jd/CqZn8hB9aAbsUCZZ+rZBCKI'),
    (5, 'cadet05', 'Курсант Комета-05', '$argon2id$v=19$m=65536,t=3,p=4$Mhk6W08Q8HMQx0AwDQUOcw$BzKz6p9TkpCxJtM+elCollraQFoeONXyPbqQFm5lzs8'),
    (6, 'cadet06', 'Курсант Комета-06', '$argon2id$v=19$m=65536,t=3,p=4$BEy1VezivHyOKxI9O/MwsA$2kEfFB12tLMgON+uFrYEM39e2JaZW50ouDTBtwswFQ4'),
    (7, 'cadet07', 'Курсант Комета-07', '$argon2id$v=19$m=65536,t=3,p=4$XspEmjqkSELm97peMp9z+g$1xVy2GcBd10ypkJbI4jgeUFyjGlGWON6DE+FHtM9P20'),
    (8, 'cadet08', 'Курсант Комета-08', '$argon2id$v=19$m=65536,t=3,p=4$VUXcOylFWESOOjMK8nj8CA$160wjYCMk7okJPxNET8z3Tv8fje+3diFxrYoVavelSw'),
    (9, 'cadet09', 'Курсант Комета-09', '$argon2id$v=19$m=65536,t=3,p=4$ShYTExJWKUVbcmlRxNv+sw$MSHnHZMBYNBqq1CcMQC7bLMO7AcA/CFd7OCf+980BRg'),
    (10, 'cadet10', 'Курсант Комета-10', '$argon2id$v=19$m=65536,t=3,p=4$sj3OuclFF+l2Qhf5kE0ZtA$Fyt+z5ySu/Qz/SXJ3K66gRi+3Hk0VeNyTsY+xbUZiu8'),
    (11, 'cadet11', 'Курсант Комета-11', '$argon2id$v=19$m=65536,t=3,p=4$PzjwWmxDZKtGCE0G5g++vg$rJarH6dMQyyJxljPYCr6V9CfQPIApM2SSdLo6c0y7To'),
    (12, 'cadet12', 'Курсант Комета-12', '$argon2id$v=19$m=65536,t=3,p=4$lluOrgTAEy99ot1Y7k5+Tg$teNQnHb6NOqPqUmYavNOMLQfBrSrHPXw9xz6Ramd/qk')
) AS accounts(n, nick, full_name, hash);

INSERT INTO users (username, mail, full_name, password_hash, role_id, university, created_at)
SELECT d.username, d.mail, d.full_name, d.hash, r.id,
       CASE WHEN d.n <> 12 THEN 'АЛА-Демо' END,
       timestamp '2025-09-01 09:00' + d.n * interval '1 day'
FROM demo_users d CROSS JOIN roles r
WHERE r.name = 'student'
ON CONFLICT (username) DO NOTHING;

DO $check$
BEGIN
    IF EXISTS (SELECT FROM demo_users d JOIN users u USING (username)
               WHERE u.mail <> d.mail OR u.password_hash <> d.hash) THEN
        RAISE EXCEPTION 'Тестовый ник уже занят другим аккаунтом';
    END IF;
END;
$check$;

-- 24 темы × 4 формата. Устойчивые даты позволяют повторять загрузку.
CREATE TEMP TABLE demo_posts ON COMMIT DROP AS
WITH prompts(n, subject, topic, question, task) AS (VALUES
    (0, 'Базы данных', 'Внешние ключи', 'Что произойдёт при удалении кафедры с предметами?', 'сравнить RESTRICT и CASCADE на двух временных таблицах'),
    (1, 'Базы данных', 'Составной ключ', 'Как запретить повторную запись на один курс?', 'проверить три разные пары ID и один дубль'),
    (2, 'Базы данных', 'LEFT JOIN', 'Как найти студентов без публикаций?', 'сравнить COUNT(*) и COUNT(p.id)'),
    (3, 'Базы данных', 'Индекс для ленты', 'Как быстро получить последние пять записей автора?', 'сопоставить планы EXPLAIN до и после создания индекса'),
    (4, 'Компьютерные сети', 'Подсети', 'Сколько адресов в блоке /27?', 'выписать границы четырёх соседних подсетей'),
    (5, 'Компьютерные сети', 'DNS', 'Почему повторный запрос иногда быстрее первого?', 'сравнить TTL в двух ответах'),
    (6, 'Компьютерные сети', 'TCP и UDP', 'Как потеря пакета влияет на передачу данных?', 'нарисовать временную диаграмму обмена'),
    (7, 'Информационные системы', 'ER-диаграмма', 'Как связать книги и авторов?', 'добавить таблицу связей и отметить ключи'),
    (8, 'Информационные системы', 'Нормализация', 'Где хранить название института?', 'разбить исходную таблицу на три связанные'),
    (9, 'Теория управления', 'Обратная связь', 'Что меняется при росте коэффициента усиления?', 'сравнить три переходные характеристики'),
    (10, 'Моделирование систем', 'Метод Эйлера', 'Как шаг влияет на точность решения?', 'уменьшить шаг вдвое и сравнить ошибки'),
    (11, 'Математический анализ', 'Пределы', 'Как раскрыть неопределённость 0/0?', 'сравнить разложение на множители и правило Лопиталя'),
    (12, 'Математический анализ', 'Производная', 'Как найти уравнение касательной?', 'построить график и проверить наклон в точке'),
    (13, 'Математический анализ', 'Интегрирование по частям', 'Что взять за u в интеграле от x·exp(x)?', 'проверить первообразную дифференцированием'),
    (14, 'Линейная алгебра', 'Метод Гаусса', 'Когда система имеет бесконечно много решений?', 'найти ранг матрицы и число свободных переменных'),
    (15, 'Линейная алгебра', 'Собственные векторы', 'Как проверить найденный вектор?', 'вычислить Av и сравнить с λv'),
    (16, 'Теория вероятностей', 'Формула Байеса', 'Как изменится вероятность после нового наблюдения?', 'построить дерево событий и подписать вероятности'),
    (17, 'Теория вероятностей', 'Дисперсия', 'Как влияет умножение случайной величины на два?', 'проверить результат на бросках кубика'),
    (18, 'Общая физика', 'Маятник', 'Как длина нити влияет на период?', 'построить график квадрата периода от длины'),
    (19, 'Общая физика', 'Закон сохранения импульса', 'Что меняется при неупругом ударе?', 'сравнить импульс и энергию до и после столкновения'),
    (20, 'Электричество и магнетизм', 'Правила Кирхгофа', 'Как выбрать направления токов в ветвях?', 'составить уравнения для двух контуров'),
    (21, 'Электричество и магнетизм', 'Электромагнитная индукция', 'Как определить знак ЭДС?', 'разобрать два направления движения магнита'),
    (22, 'Оптика', 'Дифракция', 'От чего зависит ширина центрального максимума?', 'сравнить картины для двух размеров щели'),
    (23, 'Оптика', 'Тонкая линза', 'Когда изображение получается мнимым?', 'построить ход лучей для трёх положений предмета')
)
SELECT u.id AS author_id, chosen.topic_id, f.title, f.content,
       timestamp '2025-10-01 08:00' + (t.n - 1) * interval '1 day'
           + f.k * interval '5 hours' AS created_at
FROM prompts t
CROSS JOIN LATERAL (VALUES
    (0, t.question, format(E'**%s** · %s\n\n%s Кто может показать решение на простом примере?', t.subject, t.topic, t.question)),
    (1, 'Практикум · ' || t.topic, format(E'## %s\n\nЗадание на семинар — %s.\n\n1. Запишите исходные данные.\n2. Объясните результат.', t.subject, t.task)),
    (2, 'Подготовка к зачёту · ' || t.topic, format(E'Повторяю **%s**. План на вечер\n\n- [ ] Ответить на вопрос «%s»\n- [ ] Выполнить задание — %s.', t.topic, t.question, t.task)),
    (3, 'Совместный разбор · ' || t.topic, format(E'Кто хочет позаниматься вместе после пар? Предлагаю %s.\n\n> %s\n\nПриносите свои варианты решения.', t.task, t.question))
) AS f(k, title, content)
JOIN demo_users d ON d.n = 1 + (t.n + 3 * f.k) % 11
JOIN users u USING (username, mail)
-- Чередуем преподавателей одного предмета для четырёх форматов публикаций.
JOIN (
    SELECT subject, topic_id,
           row_number() OVER (PARTITION BY subject ORDER BY topic_id) AS num,
           count(*) OVER (PARTITION BY subject) AS total
    FROM demo_topics
) AS chosen ON chosen.subject = t.subject AND chosen.num = 1 + f.k % chosen.total;

DO $validate$
BEGIN
    IF (SELECT count(*) FROM demo_posts) <> 96
       OR (SELECT count(DISTINCT topic_id) FROM demo_posts) <> 15 THEN
        RAISE EXCEPTION 'Проверьте соответствие дисциплин и топиков: ожидается 96 постов в 15 топиках';
    END IF;
END;
$validate$;

-- При повторной загрузке пропускаем уже созданные публикации.
INSERT INTO posts (author_id, topic_id, title, content, created_at)
SELECT author_id, topic_id, title, content, created_at FROM demo_posts
EXCEPT
SELECT author_id, topic_id, title, content, created_at FROM posts;

COMMIT;
