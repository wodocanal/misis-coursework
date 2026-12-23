import os
import psycopg
from psycopg_pool import AsyncConnectionPool



from psycopg.rows import dict_row


db_host = os.environ["DB_HOST"]
db_port = int(os.environ["DB_PORT"])
db_name = os.environ["POSTGRES_DB"]
db_user = os.environ["POSTGRES_USER"]
db_password = os.environ["POSTGRES_PASSWORD"]

pool = AsyncConnectionPool(
    kwargs={
        "host":db_host,
        "port":db_port,
        "dbname":db_name,
        "user":db_user,
        "password":db_password, 
        "row_factory": dict_row
    },
    min_size = 2,
    max_size = 10,
    open = False
)

async def get_db():
    async with pool.connection() as conn:
        yield conn