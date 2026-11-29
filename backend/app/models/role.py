import uuid
from sqlalchemy import Column, String, Text, Uuid
from sqlalchemy.orm import relationship
from app.database.session import Base


class Role(Base):
    __tablename__ = "roles"
    role_id = Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    role_name = Column(String(50), unique=True, nullable=False)
    description = Column(Text)
    users = relationship("User", back_populates="role")
