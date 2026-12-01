import psycopg2

from app.config import ADMIN_DSN, APP_DSN

lines = []


def log(s=""):
    print(s)
    lines.append(s)


admin = psycopg2.connect(ADMIN_DSN)
app = psycopg2.connect(APP_DSN)


def run_as_tenant(tenant_id, sql, params=None):
    """Mimics one request: SET LOCAL at the start, then a query, then end transaction."""
    try:
        with app.cursor() as cur:
            cur.execute(f"SET LOCAL app.tenant_id = {int(tenant_id)}")
            cur.execute(sql, params)
            return cur.fetchall() if cur.description else "OK"
    finally:
        app.rollback()   # ends the transaction, so SET LOCAL disappears


with admin.cursor() as cur:
    cur.execute("SELECT id, name FROM tenants ORDER BY id")
    tenants = cur.fetchall()
    cur.execute("SELECT id, title, tenant_id FROM documents ORDER BY id")
    all_docs = cur.fetchall()
admin.rollback()
tid = {name: id_ for id_, name in tenants}

log("=== 0. All rows in the table (admin/superuser, RLS bypassed) ===")
for r in all_docs:
    log(f"   {r}")

QUERY = "SELECT id, title, tenant_id FROM documents ORDER BY id"   # NO tenant filter!

for name in ("TenantA", "TenantB"):
    t = tid[name]
    other = "TenantB" if name == "TenantA" else "TenantA"
    other_ids = [r[0] for r in all_docs if r[2] == tid[other]]

    log(f"\n=== {name} (tenant_id={t}) ===")

    rows = run_as_tenant(t, QUERY)
    log(f"1. SELECT * FROM documents  (tenant filter FORGOTTEN) -> {len(rows)} rows")
    for r in rows:
        log(f"   {r}")
    assert all(r[2] == t for r in rows) and len(rows) == 2

    rows = run_as_tenant(t, "SELECT id, title FROM documents WHERE id = %s", (other_ids[0],))
    log(f"2. SELECT by id of a {other} document (id={other_ids[0]}) -> {rows}")
    assert rows == []

    rows = run_as_tenant(t, "SELECT count(*) FROM documents")
    log(f"3. SELECT count(*) FROM documents -> {rows[0][0]}")
    assert rows[0][0] == 2

    try:
        run_as_tenant(t, "INSERT INTO documents (title, content, tenant_id) VALUES ('hack','x',%s)",
                      (tid[other],))
        log(f"4. INSERT row for {other} -> ALLOWED (BAD!)")
        raise SystemExit(1)
    except psycopg2.errors.InsufficientPrivilege as e:
        log(f"4. INSERT row for {other} -> blocked: {str(e).splitlines()[0]}")

log("\n=== 5. Request that forgot SET LOCAL (no tenant set) ===")
try:
    with app.cursor() as cur:
        cur.execute(QUERY)
        cur.fetchall()
    log("   returned rows (BAD!)")
except psycopg2.Error as e:
    log(f"   blocked (fails closed): {str(e).splitlines()[0]}")
finally:
    app.rollback()

log("\nRLS PROOF PASSED for both tenants")

with open("proof_results.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))