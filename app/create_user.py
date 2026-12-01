import argparse
from getpass import getpass

from sqlalchemy.exc import IntegrityError

from .auth import password_hasher
from .config import Settings
from .db import create_session_factory
from .models import User


def main():
    parser = argparse.ArgumentParser(description="Create a SecureOps user")
    parser.add_argument("username")
    parser.add_argument("--role", choices=["admin", "analyst", "viewer"], default="viewer")
    args = parser.parse_args()
    if not 1 <= len(args.username) <= 100:
        parser.error("Username must contain 1 to 100 characters")
    password = getpass("Password: ")
    if not 12 <= len(password) <= 1024 or password != getpass("Confirm password: "):
        parser.error("Passwords must match and contain 12 to 1024 characters")
    factory = create_session_factory(Settings.from_env().database_url)
    try:
        with factory.begin() as session:
            session.add(User(username=args.username, password_hash=password_hasher.hash(password), role=args.role))
    except IntegrityError:
        parser.error("Username already exists or violates a database constraint")
    finally:
        factory.kw["bind"].dispose()


if __name__ == "__main__":
    main()
