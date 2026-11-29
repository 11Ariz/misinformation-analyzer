import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, Uuid
from sqlalchemy.orm import relationship
from app.database.session import Base


class Investigation(Base):
    __tablename__ = "investigations"
    investigation_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(Uuid(as_uuid=True), ForeignKey("claims.claim_id"), nullable=False)
    assigned_to = Column(Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=True)
    status = Column(String(50), default="open")
    priority = Column(String(30), default="medium")
    notes = Column(Text)
    evidence = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    claim = relationship("Claim", back_populates="investigations")
    assignee = relationship("User", back_populates="investigations")
