from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def login(username):
    r = client.post("/login", data={"username": username, "password": "pass123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


a_headers = login("alice")   # tenant A
b_headers = login("bob")     # tenant B

# 1) tenant A list
a_docs = client.get("/documents", headers=a_headers).json()
assert all(d["title"].startswith("A -") for d in a_docs) and len(a_docs) == 2
print("User tenantA GET /documents -> only tenant A documents")
for d in a_docs:
    print("   ", d)

# 2) tenant A reads tenant B document id
b_docs = client.get("/documents", headers=b_headers).json()
b_id = b_docs[0]["id"]
r = client.get(f"/documents/{b_id}", headers=a_headers)
print(f"User tenantA GET /documents/{{id of tenant B}} -> {r.status_code}")
assert r.status_code == 404

# 3) extra proofs: every other endpoint
b_chat_id = client.get("/chats", headers=b_headers).json()[0]["id"]
r = client.get(f"/chats/{b_chat_id}", headers=a_headers)
print(f"User tenantA GET /chats/{{id of tenant B}} -> {r.status_code}")
assert r.status_code == 404

a_chats = client.get("/chats", headers=a_headers).json()
assert all("(A)" in c["message"] for c in a_chats)
print("User tenantA GET /chats -> only tenant A chats")

# 4) tenant B user also isolated both ways
a_id = a_docs[0]["id"]
assert client.get(f"/documents/{a_id}", headers=b_headers).status_code == 404
print("User tenantB GET /documents/{id of tenant A} -> 404")

# 5) no token
assert client.get("/documents").status_code == 401
print("No token GET /documents -> 401")

print("\nALL TENANT ISOLATION CHECKS PASSED")