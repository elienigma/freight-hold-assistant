from argon2 import PasswordHasher
from argon2.exceptions import (
    VerificationError,
    InvalidHashError,
)

from src.database import connection


hasher = PasswordHasher()

VALID_ROLES = {
    "admin",
    "operations",
    "supervisor",
}

DUMMY_HASH = hasher.hash(
    "invalid-account-placeholder"
)


def create_user(username, password, email, role):

    username = username.strip().lower()
    email = email.strip()

    if not username:
        raise ValueError("Username required")

    if len(password) < 12:
        raise ValueError(
            "Password must contain at least 12 characters"
        )

    if role not in VALID_ROLES:
        raise ValueError("Invalid user role")

    if "@" not in email:
        raise ValueError("Invalid email")

    with connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO users
            (username, password_hash, email, role)
            VALUES (?, ?, ?, ?)
            """,
            (
                username,
                hasher.hash(password),
                email,
                role,
            ),
        )

        return cursor.lastrowid


def authenticate(username, password):

    with connection() as conn:

        user = conn.execute(
            """
            SELECT *
            FROM users
            WHERE username = ?
            AND active = 1
            """,
            (username.strip().lower(),),
        ).fetchone()

    password_hash = (
        user["password_hash"]
        if user else DUMMY_HASH
    )

    try:

        hasher.verify(password_hash, password)

    except (VerificationError, InvalidHashError):

        return None

    if user is None:
        return None

    return {
        "id": user["id"],
        "username": user["username"],
        "role": user["role"],
        "email": user["email"],
    }


def get_user(user_id):

    with connection() as conn:

        user = conn.execute(
            """
            SELECT id, username, role, email
            FROM users
            WHERE id = ?
            AND active = 1
            """,
            (user_id,),
        ).fetchone()

    return dict(user) if user else None


def can_approve(user):

    return bool(
        user and user["role"] in {
            "operations",
            "supervisor",
        }
    )


def can_manage_users(user):

    return bool(
        user and user["role"] == "admin"
    )


def can_view_all_tickets(user):

    return bool(
        user and user["role"] == "supervisor"
    )
