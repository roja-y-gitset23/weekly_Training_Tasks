from app.database import SessionLocal, Base, engine
from app.models import Document

Base.metadata.create_all(engine)
db = SessionLocal()
if db.query(Document).count() == 0:
    for i in range(12):
        db.add(Document(tenant_id=1, title=f"Tenant1 Doc {i+1}"))
    for i in range(3):
        db.add(Document(tenant_id=2, title=f"Tenant2 Doc {i+1}"))
    db.commit()
print("Seeded: tenant 1 = 12 docs, tenant 2 = 3 docs")
db.close()