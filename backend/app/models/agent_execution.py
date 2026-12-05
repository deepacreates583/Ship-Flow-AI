import uuid
from datetime import datetime

from sqlalchemy import (
    DateTime, ForeignKey, JSON, String, Text, func, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, primary_key=True, default=uuid.uuid4
    )
    email_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("emails.id", ondelete="SET NULL"),
        nullable=True
    )
    agent_name: Mapped[str] = mapped_column(String(100))
    execution_status: Mapped[str] = mapped_column(
        String(30), default="pending"
    )
    input_data: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )
    output_data: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    email = relationship("Email", back_populates="agent_executions")
