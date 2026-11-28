import os
import time
import pymysql
from werkzeug.security import generate_password_hash


def secret(path):
    with open(path, encoding="utf-8") as f:
        return f.read().strip()


for attempt in range(30):
    try:
        con = pymysql.connect(
            host=os.environ["DB_HOST"], user=os.environ["DB_USER"],
            password=secret(os.environ["DB_PASSWORD_FILE"]),
            database=os.environ["DB_NAME"], connect_timeout=5,
        )
        with con.cursor() as cursor:
            cursor.execute(
                "INSERT IGNORE INTO usuarios (usuario, password_hash, rol) VALUES (%s, %s, 'admin')",
                ("admin", generate_password_hash(secret(os.environ["ADMIN_PASSWORD_FILE"]))),
            )
        con.commit()
        con.close()
        print("Cuenta de administrador inicializada", flush=True)
        break
    except pymysql.MySQLError as error:
        print(f"Esperando a MySQL: {type(error).__name__} ({attempt+1}/30)", flush=True)
        time.sleep(2)
else:
    raise SystemExit("No fue posible inicializar la cuenta administrativa")
