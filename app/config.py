import os
from pathlib import Path
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_FOLDER = BASE_DIR / "app" / "static" / "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

STORE_NAME = "Najeeb General Store"
SECRET_KEY = os.environ.get("STORE_SECRET_KEY", "najeeb-store-dev-secret-change-me")

# Default admin password for local testing: admin123
_DEFAULT_ADMIN_HASH = generate_password_hash(
    os.environ.get("ADMIN_PASSWORD", "admin123")
)


def verify_admin_password(password: str) -> bool:
    if not password:
        return False
    return check_password_hash(_DEFAULT_ADMIN_HASH, password)


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
