"""Distinguish curated samples from live jobs."""

from alembic import op
import sqlalchemy as sa

revision = "9a1000000001"
down_revision = "8a1000000001"
branch_labels = depends_on = None


def upgrade():
    op.add_column(
        "jobs",
        sa.Column(
            "is_sample_listing", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
    )
    op.create_index("ix_jobs_is_sample_listing", "jobs", ["is_sample_listing"])


def downgrade():
    op.drop_index("ix_jobs_is_sample_listing", table_name="jobs")
    op.drop_column("jobs", "is_sample_listing")
