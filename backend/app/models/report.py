import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, JSON, Uuid
from app.database.session import Base


class Report(Base):
    __tablename__ = "reports"
    report_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    investigation_id = Column(Uuid(as_uuid=True), ForeignKey("investigations.investigation_id"), nullable=True)
    claim_id = Column(Uuid(as_uuid=True), ForeignKey("claims.claim_id"), nullable=True)
    generated_by = Column(Uuid(as_uuid=True), ForeignKey("users.user_id"), nullable=False)
    report_type = Column(String(50))
    format = Column(String(20))
    file_path = Column(Text)
    report_data = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
