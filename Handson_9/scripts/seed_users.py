import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.db.database import Base, SessionLocal, engine
from app.db.models import UserRow
from app.security import hash_password


def main():
    passwords = {role: os.getenv(f"DEMO_{role.upper()}_PASSWORD", "") for role in ("admin", "viewer")}
    if any(len(password) < 12 for password in passwords.values()):
        raise SystemExit("Set DEMO_ADMIN_PASSWORD and DEMO_VIEWER_PASSWORD to at least 12 characters in your environment or local .env.")
    Base.metadata.create_all(bind=engine)
    with SessionLocal.begin() as session:
        for role, password in passwords.items():
            if session.scalar(select(UserRow).where(UserRow.username == role)):
                print(f"{role}: already exists; skipped")
                continue
            session.add(UserRow(username=role, hashed_password=hash_password(password), role=role, is_active=True))
            print(f"{role}: created")


if __name__ == "__main__":
    main()
