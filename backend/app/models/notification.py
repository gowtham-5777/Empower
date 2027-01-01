from sqlalchemy import Index, event, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Created
from app.models.types import Json


class Notification(Created, Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text)
    link_path: Mapped[str | None] = mapped_column(String(500))
    is_read: Mapped[bool] = mapped_column(default=False)


class AdminAuditLog(Created, Base):
    __tablename__ = "admin_audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    admin_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    action_type: Mapped[str] = mapped_column(String(80))
    target_entity: Mapped[str] = mapped_column(String(80))
    target_id: Mapped[int]
    metadata_json: Mapped[dict] = mapped_column(Json, default=dict)


@event.listens_for(AdminAuditLog, "before_update")
@event.listens_for(AdminAuditLog, "before_delete")
def protect_audit_record(mapper, connection, target):
    raise ValueError("Admin audit records are append-only")


class PlatformEvent(Created, Base):
    __tablename__ = "platform_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    actor_email: Mapped[str | None] = mapped_column(String(320))
    actor_role_context: Mapped[str | None] = mapped_column(String(20))
    event_category: Mapped[str] = mapped_column(String(32))
    event_type: Mapped[str] = mapped_column(String(80))
    entity_type: Mapped[str | None] = mapped_column(String(80))
    entity_id: Mapped[str | None] = mapped_column(String(100))
    ip_address: Mapped[str | None] = mapped_column(String(64))
    user_agent: Mapped[str | None] = mapped_column(String(255))
    summary: Mapped[str] = mapped_column(String(500))
    metadata_json: Mapped[dict | None] = mapped_column(Json)
    __table_args__ = (
        Index("ix_platform_events_actor_user_id", "actor_user_id"),
        Index("ix_platform_events_actor_email", "actor_email"),
        Index("ix_platform_events_event_category", "event_category"),
        Index("ix_platform_events_event_type", "event_type"),
        Index("ix_platform_events_entity_type", "entity_type"),
        Index("ix_platform_events_entity_id", "entity_id"),
        Index("ix_platform_events_created_at", "created_at"),
        Index(
            "ix_platform_events_actor_user_id_created_at",
            "actor_user_id",
            "created_at",
        ),
        Index(
            "ix_platform_events_event_category_created_at",
            "event_category",
            "created_at",
        ),
    )


@event.listens_for(PlatformEvent, "before_update")
@event.listens_for(PlatformEvent, "before_delete")
def protect_event(mapper, connection, target):
    raise ValueError("Platform events are append-only")
