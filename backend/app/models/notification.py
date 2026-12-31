from sqlalchemy import event, ForeignKey, String, Text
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
