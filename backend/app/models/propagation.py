import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, Float, ForeignKey, Uuid
from sqlalchemy.orm import relationship
from app.database.session import Base


class PropagationEvent(Base):
    __tablename__ = "propagation_events"
    event_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(Uuid(as_uuid=True), ForeignKey("claims.claim_id"), nullable=False)
    source_id = Column(Uuid(as_uuid=True), ForeignKey("sources.source_id"), nullable=True)
    anonymized_node_id = Column(String(255))
    event_type = Column(String(100))
    observed_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    dataset_reference = Column(Text)
    claim = relationship("Claim", back_populates="propagation_events")
    source = relationship("Source", back_populates="propagation_events")


class NetworkEdge(Base):
    __tablename__ = "network_edges"
    edge_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_node = Column(String(255), nullable=False)
    target_node = Column(String(255), nullable=False)
    relationship_type = Column(String(100))
    weight = Column(Float, default=1.0)
    claim_id = Column(Uuid(as_uuid=True), ForeignKey("claims.claim_id"), nullable=True)
    claim = relationship("Claim", back_populates="network_edges")
