# JWT Authentication: Token Functions and Protected Endpoints

Two small Python projects that build JWT authentication step by step:

| Task | Folder | What it does |
|---|---|---|
| Task 1 | `jwt-token-functions/` | Password hashing, JWT create/decode, expired and tampered token tests |
| Task 2 | `protected-endpoints/` | FastAPI `POST /login`, protected `GET /me` and `POST /chat`, 401/403 handling |

Each folder is standalone, with its own `.env`, `requirements.txt` and database.

## Tech stack

- Python 3.10+
- FastAPI and Uvicorn (Task 2)
- python-jose (JWT), passlib with bcrypt (password hashing)
- SQLAlchemy with SQLite (default) or PostgreSQL
- python-dotenv (secrets in `.env`)

## Project structure

```
.
├── README.md
├── jwt-token-functions/        # Task 1
│   ├── .env
│   ├── requirements.txt
│   ├── db.py
│   ├── auth.py
│   ├── seed_users.py
│   └── test_tokens.py
└── protected-endpoints/        # Task 2
    ├── .env
    ├── requirements.txt
    ├── database.py
    ├── security.py
    ├── deps.py
    ├── seed_users.py
    └── main.py
```

## Environment variables

Create a `.env` file inside each project folder.

Generate a secret key:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

**Task 1 `.env`**

```
SECRET_KEY=paste_your_generated_key_here
ALGORITHM=HS256
DATABASE_URL=sqlite:///./users.db
```

**Task 2 `.env`**

```
SECRET_KEY=paste_your_generated_key_here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
DATABASE_URL=sqlite:///./app.db
```

To use PostgreSQL instead, set the URL below, install `psycopg2-binary==2.9.10` and create the database first (`CREATE DATABASE jwt_db;`):

```
DATABASE_URL=postgresql+psycopg2://postgres:YOUR_PASSWORD@localhost:5432/jwt_db
```

If the password contains special characters, URL-encode them (for example `@` becomes `%40`).

## Task 1: JWT Token Functions

### Setup (PowerShell)

```powershell
cd jwt-token-functions
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

`requirements.txt`:

```
python-jose==3.3.0
passlib[bcrypt]==1.7.4
bcrypt==4.0.1
python-dotenv==1.0.1
SQLAlchemy==2.0.36
fastapi==0.115.5
```

> `bcrypt` is pinned to 4.0.1 because newer versions break passlib with an `__about__` error.

### Run

```powershell
python seed_users.py
python test_tokens.py
```

### Functions in `auth.py`

| Function | Purpose |
|---|---|
| `hash_password(password)` | Returns a bcrypt hash |
| `verify_password(plain, hashed)` | Checks a password against its hash |
| `create_access_token(data, expires_minutes=30)` | Creates a signed JWT with an `exp` claim |
| `decode_token(token)` | Returns the payload, or raises `401 Token expired` / `401 Invalid token` |

### Expected output

```
Token created (30 min)
Decoded: {'sub': 'arun', 'exp': 1764500000}
Expired token -> 401 Token expired
Tampered token -> 401 Invalid token
```

The `exp` value differs on every run because it is the expiry timestamp.

## Task 2: Protected Endpoints

### Setup (PowerShell)

```powershell
cd protected-endpoints
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

`requirements.txt`:

```
fastapi==0.115.5
uvicorn==0.32.1
python-multipart==0.0.17
python-jose==3.3.0
passlib[bcrypt]==1.7.4
bcrypt==4.0.1
python-dotenv==1.0.1
SQLAlchemy==2.0.36
```

`python-multipart` is required for `OAuth2PasswordRequestForm`.

### Run

```powershell
python seed_users.py
uvicorn main:app --reload
```

Open Swagger UI at http://127.0.0.1:8000/docs

### Seeded users

| Username | Password | Role | Access |
|---|---|---|---|
| `arun` | `arun@123` | `user` | `/me` and `/chat` |
| `priya` | `priya@123` | `viewer` | `/me` only (403 on `/chat`) |

These are demo passwords. Passwords are stored only as bcrypt hashes, never in plain text.

### Endpoints

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/login` | none | Form login (`OAuth2PasswordRequestForm`), returns an access token |
| GET | `/me` | Bearer token | Returns the current username |
| POST | `/chat` | Bearer token and role `user` or `admin` | Returns a reply to the message |

### Status codes

| Situation | Status |
|---|---|
| Wrong username or password on `/login` | 401 |
| Missing token | 401 `Not authenticated` |
| Invalid or tampered token | 401 `Invalid token` |
| Expired token | 401 `Token expired` |
| Valid token but role not allowed | 403 `Forbidden: insufficient role` |

### Test with the Swagger Authorize button

1. Click **Authorize**.
2. Enter username `arun` and password `arun@123`. Leave `client_id` and `client_secret` empty.
3. Click **Authorize**, then **Close**.
4. Run `GET /me`. Expect **200** `{"username": "arun"}`.
5. Run `POST /chat` with `{"message": "hi"}`. Expect **200**.
6. Click **Authorize**, then **Logout**, and run `GET /me`. Expect **401**.
7. Log in as `priya` / `priya@123` and run `POST /chat`. Expect **403**.

### Test with curl (PowerShell)

```powershell
# Login
curl.exe -X POST http://127.0.0.1:8000/login -d "username=arun&password=arun@123"

# No token -> 401
curl.exe -i http://127.0.0.1:8000/me

# Valid token -> 200
$token = (curl.exe -s -X POST http://127.0.0.1:8000/login -d "username=arun&password=arun@123" | ConvertFrom-Json).access_token
curl.exe -i http://127.0.0.1:8000/me -H "Authorization: Bearer $token"

# Invalid token -> 401
curl.exe -i http://127.0.0.1:8000/me -H "Authorization: Bearer abc.def.ghi"

# priya on /chat -> 403
$ptoken = (curl.exe -s -X POST http://127.0.0.1:8000/login -d "username=priya&password=priya@123" | ConvertFrom-Json).access_token
curl.exe -i -X POST http://127.0.0.1:8000/chat -H "Authorization: Bearer $ptoken" -H "Content-Type: application/json" -d '{\"message\":\"hi\"}'
```

### Expected output

```
POST /login -> 200 {"access_token": "eyJhbGciOi...", "token_type": "bearer"}
GET /me (no token) -> 401 {"detail": "Not authenticated"}
GET /me (valid token) -> 200 {"username": "arun"}
GET /me (invalid token) -> 401 {"detail": "Invalid token"}
POST /chat (priya, role viewer) -> 403 {"detail": "Forbidden: insufficient role"}
```


## Security notes

- The secret key and algorithm live in `.env`, never in source code.
- Passwords are hashed with bcrypt before storage.
- Add this to `.gitignore` before pushing:

```
.env
venv/
*.db
__pycache__/
```