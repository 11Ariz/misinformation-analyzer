import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Float, JSON, Uuid
from sqlalchemy.orm import relationship
from app.database.session import Base


class Claim(Base):
    __tablename__ = "claims"
    claim_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_text = Column(Text, nullable=False)
    submitted_by = Column(Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    source_url = Column(Text, nullable=True)
    language = Column(String(20), default="en")
    verification_status = Column(String(50), default="unverified")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    submitter = relationship("User", back_populates="claims")
    analysis_results = relationship("AnalysisResult", back_populates="claim", cascade="all, delete-orphan")
    investigations = relationship("Investigation", back_populates="claim")
    propagation_events = relationship("PropagationEvent", back_populates="claim")
    network_edges = relationship("NetworkEdge", back_populates="claim")
    articles = relationship("Article", back_populates="claim")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"
    analysis_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(Uuid(as_uuid=True), ForeignKey("claims.claim_id"), nullable=False)
    model_name = Column(String(150))
    model_version = Column(String(50))
    classification = Column(String(50))
    confidence_score = Column(Float)
    explanation = Column(Text)
    entities = Column(JSON, default=list)
    keywords = Column(JSON, default=list)
    sentiment = Column(String(50))
    sentiment_score = Column(Float)
    topics = Column(JSON, default=list)
    embedding = Column(JSON, default=list)
    evidence_items = Column(JSON, default=list)
    signal_breakdown = Column(JSON, default=dict)
    analyzed_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    claim = relationship("Claim", back_populates="analysis_results")
