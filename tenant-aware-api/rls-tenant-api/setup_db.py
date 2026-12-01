import psycopg2
from psycopg2 import sql

from app.config import (DB_NAME, ADMIN_DSN, ADMIN_MAINT_DSN, APP_USER, APP_PASSWORD)
from app.security import hash_password

# 1) create database if missing
conn = psycopg2.connect(ADMIN_MAINT_DSN)
conn.autocommit = True
cur = conn.cursor()
cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (DB_NAME,))
if not cur.fetchone():
    cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(DB_NAME)))
    print(f"Database {DB_NAME} created")
conn.close()

# 2) run the submission SQL
conn = psycopg2.connect(ADMIN_DSN)
cur = conn.cursor()
with open("sql/01_schema_rls.sql", encoding="utf-8") as f:
    cur.execute(f.read())

# make the role password match APP_PASSWORD from .env
cur.execute(sql.SQL("ALTER ROLE {} PASSWORD {}").format(
    sql.Identifier(APP_USER), sql.Literal(APP_PASSWORD)))

# 3) seed data (admin connection, so RLS does not get in the way)
cur.execute("INSERT INTO tenants (name) VALUES ('TenantA'), ('TenantB') RETURNING id")
a_id, b_id = [r[0] for r in cur.fetchall()]

pw = hash_password("pass123")
cur.executemany(
    "INSERT INTO users (username, hashed_password, tenant_id) VALUES (%s, %s, %s)",
    [("alice", pw, a_id), ("amit", pw, a_id), ("bob", pw, b_id), ("bella", pw, b_id)],
)
cur.executemany(
    "INSERT INTO documents (title, content, tenant_id) VALUES (%s, %s, %s)",
    [
        ("A - Q1 Budget", "Tenant A budget", a_id),
        ("A - Hiring Plan", "Tenant A hiring", a_id),
        ("B - Merger Notes", "Tenant B secret merger", b_id),
        ("B - Salary Bands", "Tenant B salaries", b_id),
    ],
)
conn.commit()
conn.close()
print("Schema + RLS + seed done. Users: alice, amit (TenantA); bob, bella (TenantB). Password: pass123")