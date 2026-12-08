from getpass import getpass

from src.database import initialize, connection
from src.services.auth import create_user


def main():

    initialize()

    accounts = [
        ("admin", "admin@example.test", "admin"),
        ("operator", "operator@example.test", "operations"),
        ("supervisor", "supervisor@example.test", "supervisor"),
    ]

    for username, email, role in accounts:

        with connection() as conn:

            existing = conn.execute(
                """
                SELECT id FROM users
                WHERE username = ?
                """,
                (username,),
            ).fetchone()

        if existing:

            print(username, "already exists")
            continue

        while True:

            password = getpass(
                f"Create password for {username}: "
            )

            confirmation = getpass(
                "Confirm password: "
            )

            if password != confirmation:

                print("Passwords do not match")
                continue

            if len(password) < 12:

                print("Minimum 12 characters")
                continue

            create_user(
                username,
                password,
                email,
                role,
            )

            print("Created:", username)
            break

    print("\nUser setup completed.")


if __name__ == "__main__":
    main()
