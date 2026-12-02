from app.database import engine, Base, SessionLocal
from app.models import User

Base.metadata.create_all(engine)
db = SessionLocal()
if db.query(User).count() == 0:
    db.add_all([
        User(id=1, email="alice@example.com", tenant_id=1),
        User(id=2, email="bob@example.com", tenant_id=2),
        User(id=3, email="carol@example.com", tenant_id=1),
    ])
    db.commit()
    print("Seeded 3 users")
else:
    print("Users already exist")
db.close()