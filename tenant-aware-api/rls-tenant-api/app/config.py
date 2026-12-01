import os
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv()

DATABASE_URL = os.environ["DATABASE_URL"]          # admin URL (postgres user)
APP_USER = os.getenv("APP_USER", "app_user")
APP_PASSWORD = os.getenv("APP_PASSWORD", "app_pass")

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

_admin = make_url(DATABASE_URL)
_app = _admin.set(username=APP_USER, password=APP_PASSWORD)

DB_NAME = _admin.database


def _libpq(url):
    """psycopg2/libpq connection URI (no '+psycopg2' driver suffix)."""
    return url.set(drivername="postgresql").render_as_string(hide_password=False)


ADMIN_DSN = _libpq(_admin)                              # superuser, target DB
ADMIN_MAINT_DSN = _libpq(_admin.set(database="postgres"))  # to create the DB
APP_DSN = _libpq(_app)                                  # app_user, RLS applies
APP_URL = _app.render_as_string(hide_password=False)    # SQLAlchemy URL for FastAPI