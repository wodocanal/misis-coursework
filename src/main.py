import getpass

import psycopg

host = "127.0.0.1"
port = 5428
dbname = "mydatabase"
user = "user"
password = "12345"

with psycopg.connect(
    host=host,
    port=port,
    dbname=dbname,
    user=user,
    password=password,
) as conn:
    print("Подключение установлено!")


    cursor = conn.execute("CREATE TABLE test VALUES ('id', 'name');")

    result = cursor.fetchone()

    print(result)