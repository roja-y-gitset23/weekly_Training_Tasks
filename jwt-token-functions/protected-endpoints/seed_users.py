from database import SessionLocal, User
from security import hash_password

USERS = [
    {"username": "arun", "password": "arun@123", "role": "user"},
    {"username": "priya", "password": "priya@123", "role": "viewer"},
]

db = SessionLocal()
for u in USERS:
    if not db.query(User).filter_by(username=u["username"]).first():
        db.add(
            User(
                username=u["username"],
                hashed_password=hash_password(u["password"]),
                role=u["role"],
            )
        )
        print(f"Created user: {u['username']} (role={u['role']})")
    else:
        print(f"User already exists: {u['username']}")
db.commit()
db.close()