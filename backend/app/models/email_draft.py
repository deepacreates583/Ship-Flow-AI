import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime, ForeignKey, String, Text, func, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class EmailDraft(Base):
    __tablename__ = "email_drafts"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE")
    )
    email_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("emails.id", ondelete="SET NULL"),
        nullable=True
    )
    subject: Mapped[str] = mapped_column(String(998))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(30), default="pending_review"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user = relationship("User", back_populates="drafts")
    email = relationship("Email", back_populates="drafts")
