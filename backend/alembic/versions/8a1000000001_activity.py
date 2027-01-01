"""Platform activity stream."""

from alembic import op
from sqlalchemy import Column, Integer, ForeignKey, String, DateTime, func, JSON
from sqlalchemy.dialects.postgresql import JSONB

revision = "8a1000000001"
down_revision = "7a1000000001"


def upgrade():
    op.create_table(
        "platform_events",
        Column("id", Integer, primary_key=True),
        Column(
            "created_at",
            DateTime(timezone=True),
            server_default=func.now(),
            nullable=False,
        ),
        Column("actor_user_id", Integer, ForeignKey("users.id"), nullable=True),
        Column("actor_email", String(320), nullable=True),
        Column("actor_role_context", String(20), nullable=True),
        Column("event_category", String(32), nullable=False),
        Column("event_type", String(80), nullable=False),
        Column("entity_type", String(80), nullable=True),
        Column("entity_id", String(100), nullable=True),
        Column("ip_address", String(64), nullable=True),
        Column("user_agent", String(255), nullable=True),
        Column("summary", String(500), nullable=False),
        Column(
            "metadata_json", JSON().with_variant(JSONB(), "postgresql"), nullable=True
        ),
    )
    op.create_index(
        "ix_platform_events_actor_user_id", "platform_events", ["actor_user_id"]
    )
    op.create_index(
        "ix_platform_events_actor_email", "platform_events", ["actor_email"]
    )
    op.create_index(
        "ix_platform_events_event_category", "platform_events", ["event_category"]
    )
    op.create_index("ix_platform_events_event_type", "platform_events", ["event_type"])
    op.create_index(
        "ix_platform_events_entity_type", "platform_events", ["entity_type"]
    )
    op.create_index("ix_platform_events_entity_id", "platform_events", ["entity_id"])
    op.create_index("ix_platform_events_created_at", "platform_events", ["created_at"])
    op.create_index(
        "ix_platform_events_actor_user_id_created_at",
        "platform_events",
        ["actor_user_id", "created_at"],
    )
    op.create_index(
        "ix_platform_events_event_category_created_at",
        "platform_events",
        ["event_category", "created_at"],
    )


def downgrade():
    op.drop_table("platform_events")
