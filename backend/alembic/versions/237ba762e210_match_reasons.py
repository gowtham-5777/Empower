"""Keep reasons consistent with the score captured at application time."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "237ba762e210"
down_revision = "4899b0a48e13"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "applications",
        sa.Column(
            "match_reasons",
            sa.JSON().with_variant(postgresql.JSONB(), "postgresql"),
            nullable=False,
            server_default="[]",
        ),
    )


def downgrade():
    op.drop_column("applications", "match_reasons")
