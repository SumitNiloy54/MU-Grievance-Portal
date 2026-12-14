import secrets
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload
from backend import models

DEFAULT_CATEGORIES = [
    (1, "Sexual Harassment & Gender Bias", "Proctor"),
    (2, "Ragging & Bullying", "Proctor"),
    (3, "Academic & Teacher Issues", "DSW"),
    (4, "Hall & Campus Facilities", "Proctor"),
    (5, "Administrative Harassment", "Proctor"),
    (6, "Mental Health & Counseling", "DSW"),
    (7, "Transportation (Varsity Bus)", "DSW"),
    (8, "Financial & Fee Issues", "DSW"),
    (9, "Canteen Food Issues", "DSW"),
    (10, "Other Issues", "Proctor"),
]

VALID_STATUSES = {"Pending", "Working on it", "Solved"}


def seed_categories(db: Session) -> None:
    existing_count = db.query(models.Category).count()
    if existing_count == 0:
        for cat_id, name, authority in DEFAULT_CATEGORIES:
            db.add(models.Category(id=cat_id, name=name, authority=authority))
        db.commit()


def get_categories(db: Session) -> List[models.Category]:
    return db.query(models.Category).order_by(models.Category.id.asc()).all()


def generate_unique_tracking_id(db: Session) -> str:
    for _ in range(10):
        candidate = f"MUST-{secrets.token_hex(3).upper()}"
        exists = (
            db.query(models.Complaint.id)
            .filter(models.Complaint.tracking_id == candidate)
            .first()
        )
        if not exists:
            return candidate
    return f"MUST-{secrets.token_hex(4).upper()}"


def create_complaint(db: Session, category_id: int, description: str) -> models.Complaint:
    category = db.query(models.Category).filter(models.Category.id == category_id).first()
    if not category:
        raise ValueError("Invalid category selected.")

    cleaned_desc = description.strip()
    if len(cleaned_desc) < 5:
        raise ValueError("Please provide at least 5 characters describing your issue.")

    tracking_id = generate_unique_tracking_id(db)
    complaint = models.Complaint(
        tracking_id=tracking_id,
        category_id=category.id,
        description=cleaned_desc,
        status="Pending",
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


def get_complaint_by_tracking_id(db: Session, tracking_id: str) -> Optional[models.Complaint]:
    normalized_id = tracking_id.strip().upper()
    return (
        db.query(models.Complaint)
        .options(joinedload(models.Complaint.category))
        .filter(models.Complaint.tracking_id == normalized_id)
        .first()
    )


def get_all_complaints(db: Session, authority: Optional[str] = None) -> List[models.Complaint]:
    query = (
        db.query(models.Complaint)
        .options(joinedload(models.Complaint.category))
        .order_by(models.Complaint.created_at.desc(), models.Complaint.id.desc())
    )
    if authority in {"Proctor", "DSW"}:
        query = query.join(models.Category).filter(models.Category.authority == authority)
    return query.all()


def get_complaint_stats(complaints: List[models.Complaint]) -> dict:
    return {
        "total": len(complaints),
        "pending": sum(1 for c in complaints if c.status == "Pending"),
        "working": sum(1 for c in complaints if c.status == "Working on it"),
        "solved": sum(1 for c in complaints if c.status == "Solved"),
    }


def update_complaint_status_and_comment(
    db: Session,
    tracking_id: str,
    status: str,
    admin_comment: Optional[str] = None,
) -> Optional[models.Complaint]:
    if status not in VALID_STATUSES:
        raise ValueError("Invalid status value.")

    complaint = get_complaint_by_tracking_id(db, tracking_id)
    if not complaint:
        return None

    complaint.status = status
    if admin_comment is not None:
        cleaned_comment = admin_comment.strip()
        complaint.admin_comment = cleaned_comment if cleaned_comment else None

    db.commit()
    db.refresh(complaint)
    return complaint
