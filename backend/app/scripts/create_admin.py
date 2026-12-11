"""Create the first or an additional administrator account."""
import argparse
import getpass
from app.database.session import SessionLocal
from app.models import User, UserPreference
from app.core.security import hash_password


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()
    password = getpass.getpass("Admin password (minimum 12 characters): ")
    if len(password) < 12:
        raise SystemExit("Password must contain at least 12 characters")
    db = SessionLocal()
    try:
        email = args.email.strip().lower()
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.role = "admin"
            user.is_active = True
            user.is_verified = True
            user.hashed_password = hash_password(password)
        else:
            user = User(email=email, full_name=args.name.strip(), hashed_password=hash_password(password),
                        role="admin", is_active=True, is_verified=True)
            db.add(user)
            db.flush()
            db.add(UserPreference(user_id=user.id))
        db.commit()
        print(f"Administrator ready: {email}")
    finally:
        db.close()

if __name__ == "__main__":
    main()
