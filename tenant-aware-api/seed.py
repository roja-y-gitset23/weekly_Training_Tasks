from app.database import Base, engine, SessionLocal
from app.models import Tenant, User, Document, Chat
from app.security import hash_password

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
db = SessionLocal()

tenant_a = Tenant(name="TenantA")
tenant_b = Tenant(name="TenantB")
db.add_all([tenant_a, tenant_b])
db.commit()

pw = hash_password("pass123")
alice = User(username="alice", hashed_password=pw, tenant_id=tenant_a.id)
amit = User(username="amit", hashed_password=pw, tenant_id=tenant_a.id)
bob = User(username="bob", hashed_password=pw, tenant_id=tenant_b.id)
bella = User(username="bella", hashed_password=pw, tenant_id=tenant_b.id)
db.add_all([alice, amit, bob, bella])
db.commit()

db.add_all([
    Document(title="A - Q1 Budget", content="Tenant A budget", tenant_id=tenant_a.id),
    Document(title="A - Hiring Plan", content="Tenant A hiring", tenant_id=tenant_a.id),
    Document(title="B - Merger Notes", content="Tenant B secret merger", tenant_id=tenant_b.id),
    Document(title="B - Salary Bands", content="Tenant B salaries", tenant_id=tenant_b.id),
])
db.add_all([
    Chat(message="Hello from alice (A)", user_id=alice.id, tenant_id=tenant_a.id),
    Chat(message="Hello from bob (B)", user_id=bob.id, tenant_id=tenant_b.id),
])
db.commit()
db.close()
print("Seeded: TenantA (alice, amit), TenantB (bob, bella). Password for all: pass123")