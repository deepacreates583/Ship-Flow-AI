import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime, Float, ForeignKey, String, func, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class EmailClassification(Base):
    __tablename__ = "email_classifications"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    email_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("emails.id", ondelete="CASCADE"),
        unique=True
    )
    category: Mapped[str] = mapped_column(String(50))
    confidence: Mapped[float] = mapped_column(Float)
    model_name: Mapped[str] = mapped_column(String(100))
    model_version: Mapped[str] = mapped_column(String(50))
    classified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    email = relationship("Email", back_populates="classification")
