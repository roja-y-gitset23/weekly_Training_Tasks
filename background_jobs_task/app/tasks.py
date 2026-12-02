import time
from app.celery_app import celery_app
from app.database import SessionLocal, Base, engine
from app.models import Document

Base.metadata.create_all(engine)


@celery_app.task(name="app.tasks.reindex_tenant")
def reindex_tenant(tenant_id: int):
    start = time.perf_counter()
    print(f"[celery] reindex tenant={tenant_id} started", flush=True)
    db = SessionLocal()
    try:
        docs = db.query(Document).filter(Document.tenant_id == tenant_id).all()
        for doc in docs:
            time.sleep(1)  # pretend each document takes 1 second to index
            doc.indexed = True
        db.commit()
    finally:
        db.close()
    secs = round(time.perf_counter() - start)
    print(f"[celery] reindex tenant={tenant_id} finished ({secs} s)", flush=True)
    return {"tenant_id": tenant_id, "documents": len(docs), "seconds": secs}


@celery_app.task(name="app.tasks.reindex_all_tenants")
def reindex_all_tenants():
    print("[celery-beat] nightly job started", flush=True)
    db = SessionLocal()
    try:
        tenant_ids = [t[0] for t in db.query(Document.tenant_id).distinct().all()]
    finally:
        db.close()
    for tid in tenant_ids:
        reindex_tenant(tid)  # direct call, runs inside this task
    print("[celery-beat] nightly job finished", flush=True)