import json
import time
import urllib.parse
import urllib.request

BASE = "http://localhost:8000"
USER, PASSWORD = "admin", "Admin@12345"   # must match your .env

QUESTIONS = [
    "How many days of annual leave do full-time employees get?",
    "How many days per week can employees work remotely?",
    "Within how many days must expense claims be submitted?",
    "What is the minimum password length?",
    "How quickly does the IT helpdesk respond?",
]


def call(path, data=None, token=None, form=False):
    headers = {}
    body = None
    if data is not None:
        if form:
            body = urllib.parse.urlencode(data).encode()
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        else:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(BASE + path, data=body, headers=headers,
                                 method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


print("HEALTH:", call("/health"))
token = call("/login", {"username": USER, "password": PASSWORD}, form=True)["access_token"]
print("LOGIN OK, got JWT")

task = call("/ingest", {}, token=token)
print("INGEST queued:", task)
for _ in range(60):
    st = call(f"/ingest/{task['task_id']}", token=token)
    if st["status"] in ("SUCCESS", "FAILURE"):
        print("INGEST result:", st)
        break
    time.sleep(2)

for i, q in enumerate(QUESTIONS, 1):
    res = call("/chat", {"question": q}, token=token)
    print(f"\nQ{i}: {q}\nA{i}: {res['answer']}\nSources: {res['sources']}")