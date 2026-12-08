import os
import json
import secrets
import hmac

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import (
    FastAPI,
    Request,
    Form,
    HTTPException,
)

from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from src.database import initialize, connection
from src.services.auth import authenticate, get_user
from src.services.ownership import link_customer

from src.services.tickets import (
    get_ticket,
    approve_ticket,
    reject_ticket,
)

from src.privacy.gateway import PrivacyGateway

from src.services.real_demo_guard import (
    is_real_demo,
    validate_real_demo,
    allowed_chat,
    DEMO_CUSTOMER,
)

from fastapi.responses import JSONResponse
from src.services.ownership import normalize_customer


# Application configuration

BASE_DIR = Path(__file__).resolve().parent

SESSION_SECRET = os.getenv("SESSION_SECRET")

if not SESSION_SECRET or len(SESSION_SECRET) < 32:
    raise RuntimeError(
        "A secure SESSION_SECRET is required"
    )


@asynccontextmanager
async def lifespan(app):

    if is_real_demo():
        validate_real_demo()

    initialize()
    yield


app = FastAPI(
    title="Freight Hold Assistant",
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="freight_session",
    same_site="strict",
    https_only=False,
    max_age=3600,
)

app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)

templates = Jinja2Templates(
    directory=BASE_DIR / "templates"
)


# Security headers

@app.middleware("http")
async def security_headers(request: Request, call_next):

    path = request.url.path

    blocked = any(
        path == prefix or path.startswith(prefix + "/")
        for prefix in (
            "/chatbot",
            "/sources",
            "/historical-sources",
        )
    )

    if is_real_demo() and blocked:

        response = JSONResponse(
            status_code=403,
            content={
                "detail": (
                    "Private knowledge services are disabled "
                    "in real Telegram demo mode."
                )
            },
        )

    else:

        response = await call_next(request)

    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"

    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "style-src 'self'; "
        "script-src 'self'; "
        "img-src 'self' data:; "
        "object-src 'none'; "
        "frame-ancestors 'none'; "
        "form-action 'self'; "
        "base-uri 'self'"
    )

    if not request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-store"

    return response


# Authentication helpers

def current_user(request):

    user_id = request.session.get("user_id")

    return get_user(user_id) if user_id else None


def csrf_token(request):

    if "csrf" not in request.session:

        request.session["csrf"] = (
            secrets.token_urlsafe(32)
        )

    return request.session["csrf"]


def verify_csrf(request, token):

    expected = request.session.get("csrf", "")

    if not expected or not hmac.compare_digest(
        expected.encode("utf-8"),
        token.encode("utf-8"),
    ):

        raise HTTPException(
            status_code=403,
            detail="Invalid security token",
        )


# Health check

@app.get("/health")
def health():

    return {
        "status": "ok",
        "application": "Freight Hold Assistant",
        "version": "0.2.0",
    }


# Home and authentication routes

@app.get("/")
def home(request: Request):

    destination = (
        "/dashboard"
        if current_user(request)
        else "/login"
    )

    return RedirectResponse(
        destination,
        status_code=303,
    )


@app.get("/login")
def login_page(request: Request):

    if current_user(request):

        return RedirectResponse(
            "/dashboard",
            status_code=303,
        )

    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={
            "error": None,
            "csrf": csrf_token(request),
        },
    )


@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    csrf: str = Form(...),
):

    verify_csrf(request, csrf)

    user = None

    if len(username) <= 128 and len(password) <= 1024:

        user = authenticate(username, password)

    if not user:

        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "error": "Invalid username or password",
                "csrf": csrf_token(request),
            },
            status_code=401,
        )

    request.session.clear()

    request.session["user_id"] = user["id"]

    csrf_token(request)

    return RedirectResponse(
        "/dashboard",
        status_code=303,
    )


@app.post("/logout")
def logout(
    request: Request,
    csrf: str = Form(...),
):

    verify_csrf(request, csrf)

    request.session.clear()

    return RedirectResponse(
        "/login",
        status_code=303,
    )


# Dashboard

@app.get("/dashboard")
def dashboard(request: Request):

    user = current_user(request)

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303,
        )

    with connection() as conn:

        if user["role"] == "supervisor":

            rows = conn.execute(
                """
                SELECT id, status, created_at
                FROM tickets
                ORDER BY id DESC
                """
            ).fetchall()

        elif user["role"] == "operations":

            rows = conn.execute(
                """
                SELECT id, status, created_at
                FROM tickets
                WHERE assigned_to = ?
                ORDER BY id DESC
                """,
                (user["id"],),
            ).fetchall()

        else:

            rows = []

    tickets = [dict(row) for row in rows]

    counts = {
        "total": len(tickets),

        "pending": sum(
            t["status"] == "pending_review"
            for t in tickets
        ),

        "approved": sum(
            t["status"] in (
                "approved",
                "sending",
                "sent",
                "send_failed",
            )
            for t in tickets
        ),

        "manual": sum(
            t["status"] == "manual_review"
            for t in tickets
        ),

        "sent": sum(
            t["status"] == "sent"
            for t in tickets
        ),

        "rejected": sum(
            t["status"] == "rejected"
            for t in tickets
        ),
    }

    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": user,
            "tickets": tickets,
            "counts": counts,
            "csrf": csrf_token(request),
        },
    )


# Ticket details

@app.get("/tickets/{ticket_id}")
def ticket_details(
    request: Request,
    ticket_id: int,
):

    user = current_user(request)

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303,
        )

    ticket = get_ticket(ticket_id, user)

    if not ticket:

        raise HTTPException(
            status_code=404,
            detail="Ticket unavailable",
        )

    try:

        evidence = json.loads(
            ticket["evidence_json"]
        )

        if not isinstance(evidence, list):

            evidence = []

        evidence = [
            item for item in evidence
            if isinstance(item, dict)
            and item.get("citation")
            and item.get("text")
        ]

    except (ValueError, TypeError):

        evidence = []

    return templates.TemplateResponse(
        request=request,
        name="ticket.html",
        context={
            "user": user,
            "ticket": ticket,
            "evidence": evidence,
            "csrf": csrf_token(request),
        },
    )


# Human approval

@app.post("/tickets/{ticket_id}/approve")
def approve(
    request: Request,
    ticket_id: int,
    draft: str = Form(...),
    csrf: str = Form(...),
):

    verify_csrf(request, csrf)

    user = current_user(request)

    if not user:

        raise HTTPException(status_code=401)

    ticket = get_ticket(ticket_id, user)

    if not ticket:

        raise HTTPException(
            status_code=404,
            detail="Ticket unavailable",
        )

    try:

        draft = draft.strip()

        if not draft or len(draft) > 4000:

            raise ValueError("Invalid draft")

        evidence = json.loads(
            ticket["evidence_json"]
        )

        if (
            not isinstance(evidence, list)
            or not evidence
            or not all(
                isinstance(item, dict)
                and item.get("citation")
                and item.get("text")
                for item in evidence
            )
        ):

            raise ValueError(
                "Supporting evidence required"
            )

        gateway = PrivacyGateway()

        masked_draft = gateway.mask_text(draft)

        if masked_draft != draft:

            raise ValueError(
                "Draft contains restricted information"
            )

        approve_ticket(
            ticket_id,
            user,
            draft,
        )

    except PermissionError:

        raise HTTPException(
            status_code=403,
            detail="Approval not permitted",
        )

    except (ValueError, TypeError):

        raise HTTPException(
            status_code=400,
            detail="Draft or evidence validation failed",
        )

    return RedirectResponse(
        f"/tickets/{ticket_id}",
        status_code=303,
    )


# Ticket rejection

@app.post("/tickets/{ticket_id}/reject")
def reject(
    request: Request,
    ticket_id: int,
    csrf: str = Form(...),
):

    verify_csrf(request, csrf)

    user = current_user(request)

    if not user:

        raise HTTPException(status_code=401)

    if not get_ticket(ticket_id, user):

        raise HTTPException(
            status_code=404,
            detail="Ticket unavailable",
        )

    try:

        reject_ticket(ticket_id, user)

    except PermissionError:

        raise HTTPException(
            status_code=403,
            detail="Rejection not permitted",
        )

    return RedirectResponse(
        f"/tickets/{ticket_id}",
        status_code=303,
    )
@app.get("/admin/customers")
def customer_verification(request: Request):

    user = current_user(request)

    if not user:
        return RedirectResponse(
            "/login", status_code=303
        )

    if user["role"] != "admin":
        raise HTTPException(
            status_code=403,
            detail="Administrator access required",
        )

    with connection() as conn:

        rows = conn.execute(
            """
            SELECT chat_id, customer_ref,
                   active, created_at
            FROM chat_links
            ORDER BY created_at DESC
            """
        ).fetchall()

        links = [dict(row) for row in rows]

    return templates.TemplateResponse(
        request=request,
        name="customers.html",
        context={
            "user": user,
            "links": links,
            "csrf": csrf_token(request),
        },
    )


@app.post("/admin/customers/link")
def register_customer(
    request: Request,
    chat_id: str = Form(...),
    customer_ref: str = Form(...),
    confirmed: str = Form(...),
    csrf: str = Form(...),
):

    verify_csrf(request, csrf)

    user = current_user(request)

    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403)

    if confirmed != "yes":
        raise HTTPException(
            status_code=400,
            detail="Identity verification required",
        )

    try:

        if is_real_demo():

            validate_real_demo()

            if not allowed_chat(chat_id.strip()):
                raise PermissionError(
                    "Unauthorized demo account"
                )

            if normalize_customer(customer_ref) != (
                normalize_customer(DEMO_CUSTOMER)
            ):
                raise PermissionError(
                    "Only synthetic customer permitted"
                )

        link_customer(
            chat_id,
            customer_ref,
            user,
        )

    except PermissionError:

        raise HTTPException(
            status_code=403,
            detail="Customer linking not permitted",
        )

    except ValueError:

        raise HTTPException(
            status_code=400,
            detail="Invalid customer information",
        )

    return RedirectResponse(
        "/admin/customers",
        status_code=303,
    )


@app.post("/admin/customers/revoke")
def revoke_customer(
    request: Request,
    chat_id: str = Form(...),
    csrf: str = Form(...),
):

    verify_csrf(request, csrf)

    user = current_user(request)

    if not user or user["role"] != "admin":
        raise HTTPException(status_code=403)

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute(
            """
            UPDATE chat_links
            SET active = 0
            WHERE chat_id = ?
            AND active = 1
            """,
            (chat_id,),
        )

        if cursor.rowcount != 1:
            raise HTTPException(
                status_code=404,
                detail="Active customer link unavailable",
            )

        conn.execute(
            """
            INSERT INTO audit_logs (
                user_id, action
            )
            VALUES (?, ?)
            """,
            (
                user["id"],
                "customer_chat_revoked",
            ),
        )

    return RedirectResponse(
        "/admin/customers",
        status_code=303,
    )
# Staff chatbot

from threading import Lock
from src.agents.staff_chatbot import StaffChatbot


staff_assistant = StaffChatbot()
staff_assistant_lock = Lock()


@app.get("/chatbot")
def chatbot_page(request: Request):

    user = current_user(request)

    if not user:
        return RedirectResponse(
            "/login",
            status_code=303,
        )

    if user["role"] not in (
        "operations",
        "supervisor",
    ):
        raise HTTPException(
            status_code=403,
            detail="Staff access required",
        )

    return templates.TemplateResponse(
        request=request,
        name="chatbot.html",
        context={
            "user": user,
            "csrf": csrf_token(request),
            "question": "",
            "result": None,
        },
    )


@app.post("/chatbot")
def chatbot_question(
    request: Request,
    question: str = Form(...),
    csrf: str = Form(...),
):

    verify_csrf(request, csrf)

    user = current_user(request)

    if not user:
        raise HTTPException(status_code=401)

    if user["role"] not in (
        "operations",
        "supervisor",
    ):
        raise HTTPException(
            status_code=403,
            detail="Staff access required",
        )

    question = question.strip()

    if not question or len(question) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Invalid question",
        )

    gateway = PrivacyGateway()

    safe_question = gateway.mask_text(question)

    try:

        with staff_assistant_lock:

            result = staff_assistant.ask(
                safe_question,
                user,
            )

    except Exception:

        result = {
            "status": "unavailable",
            "answer": (
                "The knowledge service is temporarily "
                "unavailable. Please try again later."
            ),
            "citations": [],
        }

    return templates.TemplateResponse(
        request=request,
        name="chatbot.html",
        context={
            "user": user,
            "csrf": csrf_token(request),
            "question": safe_question,
            "result": result,
        },
    )
# Secure procedure citation viewer

from fastapi.responses import PlainTextResponse
from src.retrieval.source_viewer import get_approved_page


@app.get("/sources/{doc_code}/{version}/{page_number}")
def view_procedure_source(
    request: Request,
    doc_code: str,
    version: int,
    page_number: int,
):

    user = current_user(request)

    if not user:
        raise HTTPException(status_code=401)

    if user["role"] not in (
        "operations",
        "supervisor",
    ):
        raise HTTPException(
            status_code=403,
            detail="Staff access required",
        )

    try:

        source = get_approved_page(
            doc_code,
            version,
            page_number,
        )

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Source temporarily unavailable",
        )

    if not source:
        raise HTTPException(
            status_code=404,
            detail="Approved source unavailable",
        )

    content = (
        f"{source['title']}\n"
        f"{source['doc_code']} "
        f"v{source['version']}\n"
        f"Page {source['page']}\n"
        "Current approved procedure\n"
        + "=" * 50
        + "\n\n"
        + source["text"]
    )

    return PlainTextResponse(
        content,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
from src.retrieval.case_viewer import (
    get_approved_case_passage,
)


@app.get("/historical-sources/{case_id}/{page_number}/{section_number}")
def view_historical_source(
    request: Request,
    case_id: str,
    page_number: int,
    section_number: int,
):

    user = current_user(request)

    if not user:
        raise HTTPException(status_code=401)

    if user["role"] not in (
        "operations",
        "supervisor",
    ):
        raise HTTPException(
            status_code=403,
            detail="Staff access required",
        )

    try:

        source = get_approved_case_passage(
            case_id,
            page_number,
            section_number,
        )

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Historical source unavailable",
        )

    if not source:

        raise HTTPException(
            status_code=404,
            detail="Approved passage unavailable",
        )

    content = (
        f"{source['case_id']}\n"
        f"Page {source['page']}\n"
        f"Section {source['section']}: "
        f"{source['heading']}\n\n"
        "HISTORICAL CASE - REFERENCE ONLY\n"
        "Not current company policy.\n"
        "Not evidence about a current shipment.\n"
        + "=" * 50
        + "\n\n"
        + source["text"]
    )

    return PlainTextResponse(
        content,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )
