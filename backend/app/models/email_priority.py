import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime, Float, ForeignKey, String, func, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class EmailPriority(Base):
    __tablename__ = "email_priorities"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    email_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("emails.id", ondelete="CASCADE"),
        unique=True
    )
    priority_level: Mapped[str] = mapped_column(String(30))
    priority_score: Mapped[float] = mapped_column(Float)
    reasoning: Mapped[str | None] = mapped_column(
        String(1000), nullable=True
    )
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    email = relationship("Email", back_populates="priority")
