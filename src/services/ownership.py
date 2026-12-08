from src.database import connection


def normalize_customer(value):

    return " ".join(
        str(value or "").split()
    ).casefold()


def link_customer(chat_id, customer_ref, user):

    if not user or user.get("role") != "admin":
        raise PermissionError(
            "Administrator access required"
        )

    chat_id = str(chat_id).strip()
    customer_ref = str(customer_ref).strip()

    if not chat_id.isdecimal():
        raise ValueError("Invalid private chat ID")

    if not customer_ref:
        raise ValueError("Customer reference required")

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        admin = conn.execute(
            """
            SELECT id FROM users
            WHERE id = ?
            AND role = 'admin'
            AND active = 1
            """,
            (user["id"],),
        ).fetchone()

        if not admin:
            raise PermissionError(
                "Administrator access required"
            )

        conn.execute(
            """
            INSERT INTO chat_links (
                chat_id,
                customer_ref,
                verified_by,
                active
            )
            VALUES (?, ?, ?, 1)

            ON CONFLICT(chat_id)
            DO UPDATE SET
                customer_ref = excluded.customer_ref,
                verified_by = excluded.verified_by,
                active = 1
            """,
            (
                chat_id,
                customer_ref,
                user["id"],
            ),
        )

        conn.execute(
            """
            INSERT INTO audit_logs (
                user_id,
                action
            )
            VALUES (?, ?)
            """,
            (
                user["id"],
                "customer_chat_linked",
            ),
        )


def get_customer_link(chat_id):

    with connection() as conn:

        row = conn.execute(
            """
            SELECT customer_ref
            FROM chat_links
            WHERE chat_id = ?
            AND active = 1
            """,
            (str(chat_id),),
        ).fetchone()

    return row["customer_ref"] if row else None


def verify_ownership(chat_id, shipment):

    customer_ref = get_customer_link(chat_id)

    if not customer_ref or not shipment:
        return False

    job = shipment.get("job", {})

    linked_customer = normalize_customer(
        customer_ref
    )

    shipment_customer = normalize_customer(
        job.get("customer")
    )

    if not linked_customer or not shipment_customer:
        return False

    return linked_customer == shipment_customer
