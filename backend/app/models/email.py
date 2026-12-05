import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime, ForeignKey, Index, String, Text, func, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class Email(Base):
    __tablename__ = "emails"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE")
    )
    account_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("email_accounts.id", ondelete="CASCADE")
    )
    provider_message_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    thread_id: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )
    sender: Mapped[str] = mapped_column(String(255))
    recipients: Mapped[str] = mapped_column(Text)
    subject: Mapped[str] = mapped_column(String(998), default="")
    body_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    direction: Mapped[str] = mapped_column(
        String(20), default="inbound"
    )
    status: Mapped[str] = mapped_column(
        String(30), default="received"
    )
    received_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    user = relationship("User", back_populates="emails")
    account = relationship("EmailAccount", back_populates="emails")
    attachments = relationship(
        "EmailAttachment", back_populates="email",
        cascade="all, delete-orphan"
    )
    classification = relationship(
        "EmailClassification", back_populates="email",
        uselist=False, cascade="all, delete-orphan"
    )
    priority = relationship(
        "EmailPriority", back_populates="email",
        uselist=False, cascade="all, delete-orphan"
    )
    drafts = relationship("EmailDraft", back_populates="email")
    agent_executions = relationship(
        "AgentExecution", back_populates="email"
    )

    __table_args__ = (
        Index("ix_emails_user_received", "user_id", "received_at"),
    )
