import os
import psycopg2
from app.celery_app import celery


def get_conn():
    return psycopg2.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
    )


@celery.task(name="write_note")
def write_note(text: str):
    conn = get_conn()
    with conn, conn.cursor() as cur:
        cur.execute(
            "INSERT INTO notes (text, source) VALUES (%s, %s)", (text, "worker")
        )
    conn.close()
    print(f"[worker] saved note: {text}")
    return "saved"