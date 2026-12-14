import os
import secrets
from pathlib import Path
from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from backend import crud
from backend.database import get_db

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
templates = Jinja2Templates(directory=str(FRONTEND_DIR))

router = APIRouter(prefix="/admin", tags=["admin"])

ADMIN_ACCOUNTS = {
    os.getenv("PROCTOR_USER", "proctor").strip().lower(): {
        "password": os.getenv("PROCTOR_PASS", "proctor123"),
        "role_label": "Office of the Proctor",
        "authority": "Proctor",
    },
    os.getenv("DSW_USER", "dsw").strip().lower(): {
        "password": os.getenv("DSW_PASS", "dsw123"),
        "role_label": "Directorate of Students' Welfare (DSW)",
        "authority": "DSW",
    },
}


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    scope: str = Query("all"),
    db: Session = Depends(get_db),
):
    admin_user = request.session.get("admin_user")
    if not admin_user or admin_user not in ADMIN_ACCOUNTS:
        return templates.TemplateResponse(
            request=request,
            name="admin.html",
            context={"logged_in": False},
        )

    account = ADMIN_ACCOUNTS[admin_user]
    authority_filter = account["authority"] if scope == "mine" else None
    complaints = crud.get_all_complaints(db, authority=authority_filter)
    stats = crud.get_complaint_stats(complaints)

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "logged_in": True,
            "role": account["role_label"],
            "authority": account["authority"],
            "scope": scope,
            "complaints": complaints,
            "stats": stats,
        },
    )


@router.post("/login", response_class=HTMLResponse)
def admin_login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
):
    normalized_user = username.strip().lower()
    account = ADMIN_ACCOUNTS.get(normalized_user)

    if not account or not secrets.compare_digest(password, account["password"]):
        return templates.TemplateResponse(
            request=request,
            name="admin.html",
            context={
                "logged_in": False,
                "error": "Invalid Admin ID or Password.",
            },
            status_code=401,
        )

    request.session["admin_user"] = normalized_user
    return RedirectResponse(url="/admin", status_code=303)


@router.get("/logout")
def admin_logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/admin", status_code=303)


@router.post("/update-status/{tracking_id}")
def admin_update_status(
    request: Request,
    tracking_id: str,
    status: str = Form(...),
    admin_comment: str = Form(""),
    db: Session = Depends(get_db),
):
    admin_user = request.session.get("admin_user")
    if not admin_user or admin_user not in ADMIN_ACCOUNTS:
        return RedirectResponse(url="/admin", status_code=303)

    try:
        crud.update_complaint_status_and_comment(
            db=db,
            tracking_id=tracking_id,
            status=status,
            admin_comment=admin_comment,
        )
    except ValueError:
        pass

    return RedirectResponse(url="/admin", status_code=303)
