from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(u):
    r = client.post("/login", data={"username": u, "password": "pass123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


for user in ("alice", "bob"):
    h = login(user)
    docs = client.get("/debug/no-filter", headers=h).json()   # endpoint forgot the filter
    print(f"{user} GET /debug/no-filter (no WHERE tenant_id) ->")
    for d in docs:
        print("   ", d)
    assert len(docs) == 2 and len({d["tenant_id"] for d in docs}) == 1

print("API check passed: RLS hides other tenant rows even without a filter")