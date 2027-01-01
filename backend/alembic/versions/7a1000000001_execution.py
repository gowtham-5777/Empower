import secrets
from alembic import op, context
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "7a1000000001"
down_revision = "6131fbe90abc"


def upgrade():
    op.add_column(
        "engagements",
        sa.Column("signature_expires_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "engagements",
        sa.Column("scheduled_start_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "engagements",
        sa.Column("start_otp_verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "engagements",
        sa.Column("completion_requested_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "engagements",
        sa.Column("auto_release_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "engagements",
        sa.Column("no_show_reported_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "engagements", sa.Column("start_otp_code", sa.String(6), nullable=True)
    )
    op.add_column(
        "engagements",
        sa.Column("planned_days", sa.Integer(), server_default="1", nullable=False),
    )
    op.add_column(
        "engagements",
        sa.Column("verified_days", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "engagements",
        sa.Column("cancellation_policy_applied", sa.String(), nullable=True),
    )
    op.add_column(
        "engagements",
        sa.Column(
            "safety_flagged", sa.Boolean(), server_default="false", nullable=False
        ),
    )
    op.add_column(
        "applications",
        sa.Column("is_standby", sa.Boolean(), server_default="false", nullable=False),
    )
    op.add_column(
        "applications",
        sa.Column(
            "has_schedule_conflict",
            sa.Boolean(),
            server_default="false",
            nullable=False,
        ),
    )
    op.add_column(
        "applications", sa.Column("conflict_summary", sa.String(), nullable=True)
    )
    op.add_column(
        "disputes",
        sa.Column("priority", sa.String(), server_default="NORMAL", nullable=False),
    )
    op.add_column(
        "disputes",
        sa.Column(
            "is_safety_incident", sa.Boolean(), server_default="false", nullable=False
        ),
    )
    op.add_column(
        "reviews",
        sa.Column(
            "behavioral_ratings_json",
            sa.JSON().with_variant(JSONB(), "postgresql"),
            nullable=True,
        ),
    )
    op.add_column(
        "worker_profiles",
        sa.Column(
            "trust_tier", sa.String(), server_default="UNVERIFIED", nullable=False
        ),
    )
    op.add_column(
        "worker_profiles",
        sa.Column(
            "completed_engagements_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )
    op.add_column(
        "worker_profiles",
        sa.Column("no_show_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "worker_profiles",
        sa.Column(
            "completion_rate_pct", sa.Float(), server_default="100.0", nullable=False
        ),
    )
    op.add_column(
        "worker_profiles",
        sa.Column(
            "on_time_rate_pct", sa.Float(), server_default="100.0", nullable=False
        ),
    )
    op.add_column(
        "worker_profiles",
        sa.Column(
            "behavioral_summary_json",
            sa.JSON().with_variant(JSONB(), "postgresql"),
            nullable=True,
        ),
    )
    op.add_column(
        "employer_profiles",
        sa.Column(
            "behavioral_summary_json",
            sa.JSON().with_variant(JSONB(), "postgresql"),
            nullable=True,
        ),
    )
    op.add_column("messages", sa.Column("safety_warning", sa.String(), nullable=True))

    op.create_table(
        "attendance_logs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column(
            "engagement_id", sa.Integer, sa.ForeignKey("engagements.id"), nullable=False
        ),
        sa.Column("work_date", sa.Date, nullable=False),
        sa.Column("checked_in_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "checked_in_by_id", sa.Integer, sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("verified_by_employer_at", sa.DateTime(timezone=True)),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("notes", sa.String),
        sa.UniqueConstraint("engagement_id", "work_date"),
    )

    op.execute(
        """UPDATE worker_profiles SET completed_engagements_count = (
        SELECT count(*) FROM engagements WHERE worker_id=worker_profiles.user_id AND status='COMPLETED')"""
    )
    op.execute("""UPDATE worker_profiles SET trust_tier = CASE
        WHEN completed_engagements_count >= 10 AND avg_rating >= 4.7 THEN 'ELITE'
        WHEN completed_engagements_count >= 5 AND avg_rating >= 4.4 THEN 'GOLD'
        WHEN completed_engagements_count >= 2 AND avg_rating >= 4 THEN 'SILVER'
        ELSE 'BRONZE' END WHERE verification_status='VERIFIED'""")
    # Existing holds predate arrival PINs. Generate one independently per hold.
    if not context.is_offline_mode():
        conn = op.get_bind()
        for eid in conn.scalars(
            sa.text(
                "SELECT engagement_id FROM escrow_records WHERE status='FUNDS_HELD'"
            )
        ).all():
            conn.execute(
                sa.text("UPDATE engagements SET start_otp_code=:pin WHERE id=:eid"),
                dict(pin=f"{secrets.randbelow(10000):04d}", eid=eid),
            )


def downgrade():
    op.drop_table("attendance_logs")
    op.drop_column("engagements", "signature_expires_at")
    op.drop_column("engagements", "scheduled_start_at")
    op.drop_column("engagements", "start_otp_verified_at")
    op.drop_column("engagements", "completion_requested_at")
    op.drop_column("engagements", "auto_release_at")
    op.drop_column("engagements", "no_show_reported_at")
    op.drop_column("engagements", "start_otp_code")
    op.drop_column("engagements", "planned_days")
    op.drop_column("engagements", "verified_days")
    op.drop_column("engagements", "cancellation_policy_applied")
    op.drop_column("engagements", "safety_flagged")
    op.drop_column("applications", "is_standby")
    op.drop_column("applications", "has_schedule_conflict")
    op.drop_column("applications", "conflict_summary")
    op.drop_column("disputes", "priority")
    op.drop_column("disputes", "is_safety_incident")
    op.drop_column("reviews", "behavioral_ratings_json")
    op.drop_column("worker_profiles", "trust_tier")
    op.drop_column("worker_profiles", "completed_engagements_count")
    op.drop_column("worker_profiles", "no_show_count")
    op.drop_column("worker_profiles", "completion_rate_pct")
    op.drop_column("worker_profiles", "on_time_rate_pct")
    op.drop_column("worker_profiles", "behavioral_summary_json")
    op.drop_column("employer_profiles", "behavioral_summary_json")
    op.drop_column("messages", "safety_warning")
