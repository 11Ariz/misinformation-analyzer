import uuid
from sqlalchemy import Column, Text, DateTime, ForeignKey, Uuid
from sqlalchemy.orm import relationship
from app.database.session import Base


class Article(Base):
    __tablename__ = "articles"
    article_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    claim_id = Column(Uuid(as_uuid=True), ForeignKey("claims.claim_id"), nullable=False)
    source_id = Column(Uuid(as_uuid=True), ForeignKey("sources.source_id"), nullable=True)
    title = Column(Text)
    content_reference = Column(Text)
    published_at = Column(DateTime(timezone=True))
    url = Column(Text)
    claim = relationship("Claim", back_populates="articles")
    source = relationship("Source", back_populates="articles")
