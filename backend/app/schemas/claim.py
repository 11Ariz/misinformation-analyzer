from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class ClaimSubmit(BaseModel):
    claim_text: Optional[str] = None
    source_url: Optional[str] = None


class ClaimResponse(BaseModel):
    claim_id: str
    claim_text: str
    source_url: Optional[str] = None
    language: str
    verification_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AnalysisResponse(BaseModel):
    analysis_id: str
    claim_id: str
    model_name: str
    model_version: str
    classification: str
    confidence_score: float
    explanation: str
    entities: List[str]
    keywords: List[str]
    sentiment: str
    sentiment_score: float
    topics: List[str]
    analyzed_at: datetime

    model_config = {"from_attributes": True}
