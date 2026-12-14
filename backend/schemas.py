from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ComplaintCreate(BaseModel):
    category_id: int
    description: str = Field(..., min_length=5, max_length=5000)


class ComplaintStatusUpdate(BaseModel):
    status: str
    admin_comment: Optional[str] = None


class ComplaintOut(BaseModel):
    tracking_id: str
    category_id: int
    category_name: str
    assigned_authority: str
    description: str
    status: str
    admin_comment: Optional[str] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
