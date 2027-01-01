"""Private verification files and sandbox analysis."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "6131fbe90abc"
down_revision = "237ba762e210"
table = "verification_documents"
Json = sa.JSON().with_variant(JSONB(), "postgresql")
legacy = (
    "DRIVING_LICENSE",
    "PAN",
    "VOTER_ID",
    "STUDENT_ID",
    "TRADE_CERT",
    "GSTIN",
    "SHOP_EST_LICENSE",
)


def types(values):
    with op.batch_alter_table(table) as batch:
        batch.drop_constraint(op.f("ck_verification_documents_doctype"), type_="check")
        batch.create_check_constraint(
            op.f("ck_verification_documents_doctype"), sa.column("doc_type").in_(values)
        )


def upgrade():
    types(legacy + ("PASSPORT", "AADHAAR_OKYC", "TRADE_LICENSE"))
    op.create_table(
        "verification_document_blobs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("storage_key", sa.String(128), unique=True, nullable=False),
        sa.Column("content_type", sa.String(64), nullable=False),
        sa.Column("byte_size", sa.Integer, nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("data", sa.LargeBinary, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.add_column(table, sa.Column("document_number_masked", sa.String(30)))
    op.add_column(table, sa.Column("document_fingerprint", sa.String(64)))
    op.add_column(table, sa.Column("holder_name_submitted", sa.String(160)))
    op.add_column(table, sa.Column("holder_dob", sa.Date))
    op.add_column(table, sa.Column("expiry_date", sa.Date))
    op.add_column(table, sa.Column("license_class", sa.String(20)))
    op.add_column(table, sa.Column("selfie_storage_key", sa.String(128)))
    op.add_column(
        table, sa.Column("storage_backend", sa.String(20), server_default="db")
    )
    op.add_column(table, sa.Column("storage_key", sa.String(128)))
    op.add_column(
        table, sa.Column("kyc_provider", sa.String(32), server_default="SANDBOX_ENGINE")
    )
    op.add_column(table, sa.Column("auto_score", sa.Integer))
    op.add_column(table, sa.Column("auto_verdict", sa.String(24)))
    op.add_column(table, sa.Column("analysis_report_json", Json))
    op.add_column(table, sa.Column("verified_at", sa.DateTime(timezone=True)))
    op.create_index(
        "ix_verification_documents_document_fingerprint",
        table,
        ["document_fingerprint"],
    )


def downgrade():
    types(legacy)
    op.drop_index("ix_verification_documents_document_fingerprint", table_name=table)
    for name in [
        "document_number_masked",
        "document_fingerprint",
        "holder_name_submitted",
        "holder_dob",
        "expiry_date",
        "license_class",
        "selfie_storage_key",
        "storage_backend",
        "storage_key",
        "kyc_provider",
        "auto_score",
        "auto_verdict",
        "analysis_report_json",
        "verified_at",
    ]:
        op.drop_column(table, name)
    op.drop_table("verification_document_blobs")
