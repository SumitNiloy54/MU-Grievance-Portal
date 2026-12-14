from pathlib import Path
from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from backend import crud
from backend.database import get_db

FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend"
templates = Jinja2Templates(directory=str(FRONTEND_DIR))

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def home(
    request: Request,
    tab: str = Query("submit"),
    db: Session = Depends(get_db),
):
    active_tab = "track" if tab == "track" else "submit"
    categories = crud.get_categories(db)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "tab": active_tab,
            "categories": categories,
        },
    )


@router.post("/", response_class=HTMLResponse)
def submit_complaint(
    request: Request,
    category_id: int = Form(...),
    description: str = Form(...),
    db: Session = Depends(get_db),
):
    categories = crud.get_categories(db)
    try:
        complaint = crud.create_complaint(
            db=db,
            category_id=category_id,
            description=description,
        )
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "tab": "submit",
                "categories": categories,
                "tracking_id": complaint.tracking_id,
            },
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "tab": "submit",
                "categories": categories,
                "error": str(exc),
            },
            status_code=400,
        )
    except Exception:
        db.rollback()
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "tab": "submit",
                "categories": categories,
                "error": "Could not submit your complaint right now. Please try again.",
            },
            status_code=500,
        )


@router.post("/track", response_class=HTMLResponse)
def track_complaint(
    request: Request,
    tracking_id: str = Form(...),
    db: Session = Depends(get_db),
):
    normalized_id = tracking_id.strip().upper()
    complaint = crud.get_complaint_by_tracking_id(db, normalized_id)

    if not complaint:
        return templates.TemplateResponse(
            request=request,
            name="index.html",
            context={
                "tab": "track",
                "searched_id": normalized_id,
                "error": "No complaint found with that Tracking ID. Please check and try again.",
            },
            status_code=404,
        )

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "tab": "track",
            "searched_id": normalized_id,
            "status": complaint.status,
            "admin_comment": complaint.admin_comment,
            "assigned_authority": complaint.assigned_authority,
        },
    )
