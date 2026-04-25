from sqlalchemy import Column, PrimaryKeyConstraint, String, DateTime, Boolean
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime, timezone

class Base(DeclarativeBase):
    pass


class ProcessedMessage(Base):
    __tablename__ = "processed_messages"

    message_id = Column(String(255))
    worker_type = Column(String(50), nullable=False)
    processed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    success = Column(Boolean, default=True)
    error_message = Column(String(500), nullable=True)

    __table_args__ = (
        PrimaryKeyConstraint('message_id', 'worker_type'),
    )

    def __repr__(self):
        return f"<ProcessedMessage(message_id={self.message_id}, worker_type={self.worker_type})>"
