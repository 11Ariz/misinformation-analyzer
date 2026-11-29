from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class InvestigationCreate(BaseModel):
    claim_id: str
    priority: str = "medium"
    notes: Optional[str] = None


class InvestigationUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None
    notes: Optional[str] = None


class InvestigationResponse(BaseModel):
    investigation_id: str
    claim_id: str
    status: str
    priority: str
    notes: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
