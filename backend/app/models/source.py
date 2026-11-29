import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, Uuid
from sqlalchemy.orm import relationship
from app.database.session import Base


class Source(Base):
    __tablename__ = "sources"
    source_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_name = Column(String(255), nullable=False)
    domain = Column(String(255), unique=True, nullable=False, index=True)
    source_type = Column(String(100))
    source_url = Column(Text)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    articles = relationship("Article", back_populates="source")
    propagation_events = relationship("PropagationEvent", back_populates="source")
