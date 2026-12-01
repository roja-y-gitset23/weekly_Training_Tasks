from db import SessionLocal, User
from auth import hash_password

USERS = [
    {"username": "arun", "password": "arun@123"},
    {"username": "priya", "password": "priya@123"},
]

db = SessionLocal()
for u in USERS:
    if not db.query(User).filter_by(username=u["username"]).first():
        db.add(User(username=u["username"], hashed_password=hash_password(u["password"])))
        print(f"Created user: {u['username']} (password stored hashed)")
    else:
        print(f"User already exists: {u['username']}")
db.commit()
db.close()