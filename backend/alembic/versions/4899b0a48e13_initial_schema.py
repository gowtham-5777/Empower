"""provision schema"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import Text
from sqlalchemy.dialects import postgresql

revision = "4899b0a48e13"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "cities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("state", sa.String(length=80), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cities")),
        sa.UniqueConstraint("name", name=op.f("uq_cities_name")),
        sa.UniqueConstraint("slug", name=op.f("uq_cities_slug")),
    )
    op.create_table(
        "job_categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("icon_name", sa.String(length=50), nullable=False),
        sa.Column("requires_license", sa.Boolean(), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_job_categories")),
        sa.UniqueConstraint("slug", name=op.f("uq_job_categories_slug")),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("(true)"), nullable=False
        ),
        sa.Column(
            "is_admin", sa.Boolean(), server_default=sa.text("(false)"), nullable=False
        ),
        sa.Column("token_version", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "token_version >= 0", name=op.f("ck_users_token_version_nonnegative")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
        sa.UniqueConstraint("phone", name=op.f("uq_users_phone")),
    )
    op.create_table(
        "admin_audit_logs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("admin_id", sa.Integer(), nullable=False),
        sa.Column("action_type", sa.String(length=80), nullable=False),
        sa.Column("target_entity", sa.String(length=80), nullable=False),
        sa.Column("target_id", sa.Integer(), nullable=False),
        sa.Column(
            "metadata_json",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["admin_id"], ["users.id"], name=op.f("fk_admin_audit_logs_admin_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_admin_audit_logs")),
    )
    op.create_index(
        op.f("ix_admin_audit_logs_admin_id"),
        "admin_audit_logs",
        ["admin_id"],
        unique=False,
    )
    op.create_table(
        "localities",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("city_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("pincode", sa.String(length=6), nullable=False),
        sa.ForeignKeyConstraint(
            ["city_id"], ["cities.id"], name=op.f("fk_localities_city_id_cities")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_localities")),
        sa.UniqueConstraint("city_id", "name", name=op.f("uq_localities_city_id")),
        sa.UniqueConstraint("id", "city_id", name=op.f("uq_localities_id")),
    )
    op.create_index(
        op.f("ix_localities_city_id"), "localities", ["city_id"], unique=False
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("link_path", sa.String(length=500), nullable=True),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_notifications_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
    )
    op.create_index(
        op.f("ix_notifications_user_id"), "notifications", ["user_id"], unique=False
    )
    op.create_table(
        "verification_documents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "target_workspace",
            sa.Enum(
                "WORKER",
                "EMPLOYER",
                name="workspace",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "doc_type",
            sa.Enum(
                "DRIVING_LICENSE",
                "PAN",
                "VOTER_ID",
                "STUDENT_ID",
                "TRADE_CERT",
                "GSTIN",
                "SHOP_EST_LICENSE",
                name="doctype",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("doc_number_masked", sa.String(length=30), nullable=False),
        sa.Column("file_url", sa.String(length=500), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "PENDING",
                "APPROVED",
                "REJECTED",
                name="documentstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("reviewed_by", sa.Integer(), nullable=True),
        sa.Column("reviewer_notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["reviewed_by"],
            ["users.id"],
            name=op.f("fk_verification_documents_reviewed_by_users"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_verification_documents_user_id_users"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_verification_documents")),
    )
    op.create_index(
        op.f("ix_verification_documents_status"),
        "verification_documents",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_verification_documents_user_id"),
        "verification_documents",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "employer_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column(
            "employer_type",
            sa.Enum(
                "INDIVIDUAL",
                "ORGANIZATION",
                name="employertype",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("business_name", sa.String(length=160), nullable=True),
        sa.Column("industry", sa.String(length=100), nullable=True),
        sa.Column("business_reg_number", sa.String(length=80), nullable=True),
        sa.Column("city_id", sa.Integer(), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=False),
        sa.Column("bio", sa.Text(), nullable=False),
        sa.Column("logo_url", sa.String(length=500), nullable=True),
        sa.Column(
            "verification_status",
            sa.Enum(
                "UNVERIFIED",
                "PENDING",
                "VERIFIED",
                "REJECTED",
                name="verificationstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("avg_rating", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_reviews", sa.Integer(), nullable=False),
        sa.Column("onboarding_completed", sa.Boolean(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "employer_type != 'ORGANIZATION' OR (business_name IS NOT NULL AND industry IS NOT NULL AND business_reg_number IS NOT NULL)",
            name=op.f("ck_employer_profiles_organization_fields"),
        ),
        sa.CheckConstraint(
            "avg_rating BETWEEN 0 AND 5 AND total_reviews >= 0",
            name=op.f("ck_employer_profiles_valid_rating"),
        ),
        sa.ForeignKeyConstraint(
            ["city_id"], ["cities.id"], name=op.f("fk_employer_profiles_city_id_cities")
        ),
        sa.ForeignKeyConstraint(
            ["locality_id", "city_id"],
            ["localities.id", "localities.city_id"],
            name=op.f("fk_employer_profiles_locality_id_localities"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_employer_profiles_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_employer_profiles")),
        sa.UniqueConstraint("user_id", name=op.f("uq_employer_profiles_user_id")),
    )
    op.create_index(
        op.f("ix_employer_profiles_city_id"),
        "employer_profiles",
        ["city_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_employer_profiles_locality_id"),
        "employer_profiles",
        ["locality_id"],
        unique=False,
    )
    op.create_table(
        "jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("employer_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("city_id", sa.Integer(), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "employment_type",
            sa.Enum(
                "DAILY_WAGE",
                "PART_TIME",
                "TEMPORARY",
                "SEASONAL",
                "CONTRACTUAL",
                "TASK_BASED",
                "FULL_TIME",
                name="employmenttype",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "compensation_min", sa.Numeric(precision=12, scale=2), nullable=False
        ),
        sa.Column(
            "compensation_max", sa.Numeric(precision=12, scale=2), nullable=False
        ),
        sa.Column(
            "pay_frequency",
            sa.Enum(
                "HOURLY",
                "DAILY",
                "WEEKLY",
                "MONTHLY",
                "FIXED",
                name="wageunit",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("duration_text", sa.String(length=120), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("working_hours", sa.String(length=120), nullable=False),
        sa.Column(
            "required_skills",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("vacancies", sa.Integer(), nullable=False),
        sa.Column("vacancies_filled", sa.Integer(), nullable=False),
        sa.Column("is_bulk_campaign", sa.Boolean(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "DRAFT",
                "OPEN",
                "FILLED",
                "CLOSED",
                "CANCELLED",
                "EXPIRED",
                name="jobstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "compensation_min >= 0 AND compensation_max >= compensation_min",
            name=op.f("ck_jobs_valid_compensation"),
        ),
        sa.CheckConstraint(
            "vacancies >= 1 AND vacancies_filled >= 0 AND vacancies_filled <= vacancies",
            name=op.f("ck_jobs_valid_capacity"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["job_categories.id"],
            name=op.f("fk_jobs_category_id_job_categories"),
        ),
        sa.ForeignKeyConstraint(
            ["city_id"], ["cities.id"], name=op.f("fk_jobs_city_id_cities")
        ),
        sa.ForeignKeyConstraint(
            ["employer_id"], ["users.id"], name=op.f("fk_jobs_employer_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["locality_id", "city_id"],
            ["localities.id", "localities.city_id"],
            name=op.f("fk_jobs_locality_id_localities"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_jobs")),
    )
    op.create_index(op.f("ix_jobs_category_id"), "jobs", ["category_id"], unique=False)
    op.create_index(
        "ix_jobs_discovery", "jobs", ["city_id", "category_id", "status"], unique=False
    )
    op.create_index(op.f("ix_jobs_employer_id"), "jobs", ["employer_id"], unique=False)
    op.create_index(op.f("ix_jobs_locality_id"), "jobs", ["locality_id"], unique=False)
    op.create_table(
        "worker_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("city_id", sa.Integer(), nullable=False),
        sa.Column("locality_id", sa.Integer(), nullable=False),
        sa.Column(
            "primary_category_ids",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column(
            "skills",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("experience_years", sa.Integer(), nullable=False),
        sa.Column("expected_wage", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "wage_unit",
            sa.Enum(
                "HOURLY",
                "DAILY",
                "WEEKLY",
                "MONTHLY",
                "FIXED",
                name="wageunit",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "availability_status",
            sa.Enum(
                "AVAILABLE",
                "BUSY",
                "UNAVAILABLE",
                name="availability",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("bio", sa.Text(), nullable=False),
        sa.Column(
            "languages",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column(
            "verification_status",
            sa.Enum(
                "UNVERIFIED",
                "PENDING",
                "VERIFIED",
                "REJECTED",
                name="verificationstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("avg_rating", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("total_reviews", sa.Integer(), nullable=False),
        sa.Column("onboarding_completed", sa.Boolean(), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "avg_rating BETWEEN 0 AND 5 AND total_reviews >= 0",
            name=op.f("ck_worker_profiles_valid_rating"),
        ),
        sa.CheckConstraint(
            "experience_years >= 0 AND expected_wage >= 0",
            name=op.f("ck_worker_profiles_nonnegative_work_values"),
        ),
        sa.ForeignKeyConstraint(
            ["city_id"], ["cities.id"], name=op.f("fk_worker_profiles_city_id_cities")
        ),
        sa.ForeignKeyConstraint(
            ["locality_id", "city_id"],
            ["localities.id", "localities.city_id"],
            name=op.f("fk_worker_profiles_locality_id_localities"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], name=op.f("fk_worker_profiles_user_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_worker_profiles")),
        sa.UniqueConstraint("user_id", name=op.f("uq_worker_profiles_user_id")),
    )
    op.create_index(
        op.f("ix_worker_profiles_city_id"), "worker_profiles", ["city_id"], unique=False
    )
    op.create_index(
        op.f("ix_worker_profiles_locality_id"),
        "worker_profiles",
        ["locality_id"],
        unique=False,
    )
    op.create_table(
        "applications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("worker_id", sa.Integer(), nullable=False),
        sa.Column("match_score", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("cover_note", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "APPLIED",
                "SHORTLISTED",
                "ACCEPTED",
                "REJECTED",
                "WITHDRAWN",
                name="applicationstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "applied_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "match_score BETWEEN 0 AND 100",
            name=op.f("ck_applications_match_score_range"),
        ),
        sa.ForeignKeyConstraint(
            ["job_id"], ["jobs.id"], name=op.f("fk_applications_job_id_jobs")
        ),
        sa.ForeignKeyConstraint(
            ["worker_id"], ["users.id"], name=op.f("fk_applications_worker_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_applications")),
    )
    op.create_index(
        op.f("ix_applications_job_id"), "applications", ["job_id"], unique=False
    )
    op.create_index(
        op.f("ix_applications_worker_id"), "applications", ["worker_id"], unique=False
    )
    op.create_index(
        "uq_active_application",
        "applications",
        ["job_id", "worker_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('APPLIED', 'SHORTLISTED', 'ACCEPTED')"),
        sqlite_where=sa.text("status IN ('APPLIED', 'SHORTLISTED', 'ACCEPTED')"),
    )
    op.create_table(
        "conversations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("employer_id", sa.Integer(), nullable=False),
        sa.Column("worker_id", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "employer_id != worker_id",
            name=op.f("ck_conversations_distinct_participants"),
        ),
        sa.ForeignKeyConstraint(
            ["employer_id"],
            ["users.id"],
            name=op.f("fk_conversations_employer_id_users"),
        ),
        sa.ForeignKeyConstraint(
            ["job_id"], ["jobs.id"], name=op.f("fk_conversations_job_id_jobs")
        ),
        sa.ForeignKeyConstraint(
            ["worker_id"], ["users.id"], name=op.f("fk_conversations_worker_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_conversations")),
        sa.UniqueConstraint(
            "job_id", "employer_id", "worker_id", name=op.f("uq_conversations_job_id")
        ),
    )
    op.create_index(
        op.f("ix_conversations_employer_id"),
        "conversations",
        ["employer_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_conversations_job_id"), "conversations", ["job_id"], unique=False
    )
    op.create_index(
        op.f("ix_conversations_worker_id"), "conversations", ["worker_id"], unique=False
    )
    op.create_table(
        "engagements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("job_id", sa.Integer(), nullable=False),
        sa.Column("application_id", sa.Integer(), nullable=False),
        sa.Column("employer_id", sa.Integer(), nullable=False),
        sa.Column("worker_id", sa.Integer(), nullable=False),
        sa.Column("agreed_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("platform_fee_pct", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column(
            "platform_fee_amount", sa.Numeric(precision=12, scale=2), nullable=False
        ),
        sa.Column(
            "net_worker_amount", sa.Numeric(precision=12, scale=2), nullable=False
        ),
        sa.Column(
            "contract_terms_json",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("employer_signed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("worker_signed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "status",
            sa.Enum(
                "PENDING_SIGNATURE",
                "ACTIVE",
                "COMPLETION_REQUESTED",
                "COMPLETED",
                "DISPUTED",
                "CANCELLED",
                name="engagementstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "agreed_amount = platform_fee_amount + net_worker_amount",
            name=op.f("ck_engagements_amount_balance"),
        ),
        sa.CheckConstraint(
            "agreed_amount > 0 AND platform_fee_amount >= 0 AND net_worker_amount >= 0",
            name=op.f("ck_engagements_positive_amounts"),
        ),
        sa.CheckConstraint(
            "employer_id != worker_id",
            name=op.f("ck_engagements_distinct_participants"),
        ),
        sa.CheckConstraint(
            "platform_fee_pct BETWEEN 3 AND 6", name=op.f("ck_engagements_tiered_fee")
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["applications.id"],
            name=op.f("fk_engagements_application_id_applications"),
        ),
        sa.ForeignKeyConstraint(
            ["employer_id"], ["users.id"], name=op.f("fk_engagements_employer_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["job_id"], ["jobs.id"], name=op.f("fk_engagements_job_id_jobs")
        ),
        sa.ForeignKeyConstraint(
            ["worker_id"], ["users.id"], name=op.f("fk_engagements_worker_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_engagements")),
        sa.UniqueConstraint(
            "application_id", name=op.f("uq_engagements_application_id")
        ),
    )
    op.create_index(
        op.f("ix_engagements_employer_id"), "engagements", ["employer_id"], unique=False
    )
    op.create_index(
        op.f("ix_engagements_job_id"), "engagements", ["job_id"], unique=False
    )
    op.create_index(
        op.f("ix_engagements_worker_id"), "engagements", ["worker_id"], unique=False
    )
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", sa.Integer(), nullable=False),
        sa.Column("sender_id", sa.Integer(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["conversation_id"],
            ["conversations.id"],
            name=op.f("fk_messages_conversation_id_conversations"),
        ),
        sa.ForeignKeyConstraint(
            ["sender_id"], ["users.id"], name=op.f("fk_messages_sender_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_messages")),
    )
    op.create_index(
        op.f("ix_messages_conversation_id"),
        "messages",
        ["conversation_id"],
        unique=False,
    )
    op.create_table(
        "disputes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("engagement_id", sa.Integer(), nullable=False),
        sa.Column("raised_by_id", sa.Integer(), nullable=False),
        sa.Column("reason_category", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "evidence_urls",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("counter_statement", sa.Text(), nullable=True),
        sa.Column(
            "counter_evidence_urls",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "OPEN",
                "UNDER_REVIEW",
                "RESOLVED",
                name="disputestatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "resolution_type",
            sa.Enum(
                "RELEASE_WORKER",
                "PARTIAL_SPLIT",
                "REFUND_EMPLOYER",
                name="resolutiontype",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=True,
        ),
        sa.Column("worker_payout_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column("resolved_by", sa.Integer(), nullable=True),
        sa.Column("admin_notes", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status != 'RESOLVED' OR (resolution_type IS NOT NULL AND resolved_by IS NOT NULL AND resolved_at IS NOT NULL AND worker_payout_pct IS NOT NULL)",
            name=op.f("ck_disputes_resolution_required"),
        ),
        sa.CheckConstraint(
            "worker_payout_pct BETWEEN 0 AND 100", name=op.f("ck_disputes_payout_range")
        ),
        sa.ForeignKeyConstraint(
            ["engagement_id"],
            ["engagements.id"],
            name=op.f("fk_disputes_engagement_id_engagements"),
        ),
        sa.ForeignKeyConstraint(
            ["raised_by_id"], ["users.id"], name=op.f("fk_disputes_raised_by_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["resolved_by"], ["users.id"], name=op.f("fk_disputes_resolved_by_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_disputes")),
    )
    op.create_index(
        op.f("ix_disputes_engagement_id"), "disputes", ["engagement_id"], unique=False
    )
    op.create_index(op.f("ix_disputes_status"), "disputes", ["status"], unique=False)
    op.create_table(
        "escrow_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("engagement_id", sa.Integer(), nullable=False),
        sa.Column(
            "mode",
            sa.Enum(
                "SANDBOX_RAZORPAY",
                "SANDBOX_SIMULATED",
                name="escrowmode",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("razorpay_order_id", sa.String(length=100), nullable=True),
        sa.Column("razorpay_payment_id", sa.String(length=100), nullable=True),
        sa.Column("gross_amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "platform_fee_amount", sa.Numeric(precision=12, scale=2), nullable=False
        ),
        sa.Column(
            "net_worker_amount", sa.Numeric(precision=12, scale=2), nullable=False
        ),
        sa.Column(
            "status",
            sa.Enum(
                "INITIATED",
                "FUNDS_HELD",
                "WORK_STARTED",
                "COMPLETION_REQUESTED",
                "RELEASED",
                "PARTIALLY_SETTLED",
                "DISPUTED",
                "REFUNDED",
                name="escrowstatus",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "gross_amount = platform_fee_amount + net_worker_amount",
            name=op.f("ck_escrow_records_amount_balance"),
        ),
        sa.CheckConstraint(
            "gross_amount > 0 AND platform_fee_amount >= 0 AND net_worker_amount >= 0",
            name=op.f("ck_escrow_records_positive_amounts"),
        ),
        sa.ForeignKeyConstraint(
            ["engagement_id"],
            ["engagements.id"],
            name=op.f("fk_escrow_records_engagement_id_engagements"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_escrow_records")),
        sa.UniqueConstraint(
            "engagement_id", name=op.f("uq_escrow_records_engagement_id")
        ),
        sa.UniqueConstraint(
            "razorpay_order_id", name=op.f("uq_escrow_records_razorpay_order_id")
        ),
        sa.UniqueConstraint(
            "razorpay_payment_id", name=op.f("uq_escrow_records_razorpay_payment_id")
        ),
    )
    op.create_index(
        op.f("ix_escrow_records_status"), "escrow_records", ["status"], unique=False
    )
    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("engagement_id", sa.Integer(), nullable=False),
        sa.Column("reviewer_id", sa.Integer(), nullable=False),
        sa.Column("reviewee_id", sa.Integer(), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "rating BETWEEN 1 AND 5", name=op.f("ck_reviews_rating_range")
        ),
        sa.CheckConstraint(
            "reviewer_id != reviewee_id", name=op.f("ck_reviews_no_self_review")
        ),
        sa.ForeignKeyConstraint(
            ["engagement_id"],
            ["engagements.id"],
            name=op.f("fk_reviews_engagement_id_engagements"),
        ),
        sa.ForeignKeyConstraint(
            ["reviewee_id"], ["users.id"], name=op.f("fk_reviews_reviewee_id_users")
        ),
        sa.ForeignKeyConstraint(
            ["reviewer_id"], ["users.id"], name=op.f("fk_reviews_reviewer_id_users")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reviews")),
        sa.UniqueConstraint(
            "engagement_id", "reviewer_id", name=op.f("uq_reviews_engagement_id")
        ),
    )
    op.create_index(
        op.f("ix_reviews_engagement_id"), "reviews", ["engagement_id"], unique=False
    )
    op.create_index(
        op.f("ix_reviews_reviewee_id"), "reviews", ["reviewee_id"], unique=False
    )
    op.create_table(
        "ledger_entries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("escrow_id", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=160), nullable=False),
        sa.Column(
            "entry_type",
            sa.Enum(
                "DEBIT",
                "CREDIT",
                name="entrytype",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "account_bucket",
            sa.Enum(
                "EMPLOYER_SANDBOX",
                "ESCROW_HOLD",
                "PLATFORM_FEE",
                "WORKER_PAYOUT",
                name="accountbucket",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "amount > 0", name=op.f("ck_ledger_entries_positive_amount")
        ),
        sa.ForeignKeyConstraint(
            ["escrow_id"],
            ["escrow_records.id"],
            name=op.f("fk_ledger_entries_escrow_id_escrow_records"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ledger_entries")),
        sa.UniqueConstraint(
            "idempotency_key", name=op.f("uq_ledger_entries_idempotency_key")
        ),
    )
    op.create_index(
        op.f("ix_ledger_entries_escrow_id"),
        "ledger_entries",
        ["escrow_id"],
        unique=False,
    )


def downgrade():
    op.drop_index(op.f("ix_ledger_entries_escrow_id"), table_name="ledger_entries")
    op.drop_table("ledger_entries")
    op.drop_index(op.f("ix_reviews_reviewee_id"), table_name="reviews")
    op.drop_index(op.f("ix_reviews_engagement_id"), table_name="reviews")
    op.drop_table("reviews")
    op.drop_index(op.f("ix_escrow_records_status"), table_name="escrow_records")
    op.drop_table("escrow_records")
    op.drop_index(op.f("ix_disputes_status"), table_name="disputes")
    op.drop_index(op.f("ix_disputes_engagement_id"), table_name="disputes")
    op.drop_table("disputes")
    op.drop_index(op.f("ix_messages_conversation_id"), table_name="messages")
    op.drop_table("messages")
    op.drop_index(op.f("ix_engagements_worker_id"), table_name="engagements")
    op.drop_index(op.f("ix_engagements_job_id"), table_name="engagements")
    op.drop_index(op.f("ix_engagements_employer_id"), table_name="engagements")
    op.drop_table("engagements")
    op.drop_index(op.f("ix_conversations_worker_id"), table_name="conversations")
    op.drop_index(op.f("ix_conversations_job_id"), table_name="conversations")
    op.drop_index(op.f("ix_conversations_employer_id"), table_name="conversations")
    op.drop_table("conversations")
    op.drop_index(
        "uq_active_application",
        table_name="applications",
        postgresql_where=sa.text("status IN ('APPLIED', 'SHORTLISTED', 'ACCEPTED')"),
        sqlite_where=sa.text("status IN ('APPLIED', 'SHORTLISTED', 'ACCEPTED')"),
    )
    op.drop_index(op.f("ix_applications_worker_id"), table_name="applications")
    op.drop_index(op.f("ix_applications_job_id"), table_name="applications")
    op.drop_table("applications")
    op.drop_index(op.f("ix_worker_profiles_locality_id"), table_name="worker_profiles")
    op.drop_index(op.f("ix_worker_profiles_city_id"), table_name="worker_profiles")
    op.drop_table("worker_profiles")
    op.drop_index(op.f("ix_jobs_locality_id"), table_name="jobs")
    op.drop_index(op.f("ix_jobs_employer_id"), table_name="jobs")
    op.drop_index("ix_jobs_discovery", table_name="jobs")
    op.drop_index(op.f("ix_jobs_category_id"), table_name="jobs")
    op.drop_table("jobs")
    op.drop_index(
        op.f("ix_employer_profiles_locality_id"), table_name="employer_profiles"
    )
    op.drop_index(op.f("ix_employer_profiles_city_id"), table_name="employer_profiles")
    op.drop_table("employer_profiles")
    op.drop_index(
        op.f("ix_verification_documents_user_id"), table_name="verification_documents"
    )
    op.drop_index(
        op.f("ix_verification_documents_status"), table_name="verification_documents"
    )
    op.drop_table("verification_documents")
    op.drop_index(op.f("ix_notifications_user_id"), table_name="notifications")
    op.drop_table("notifications")
    op.drop_index(op.f("ix_localities_city_id"), table_name="localities")
    op.drop_table("localities")
    op.drop_index(op.f("ix_admin_audit_logs_admin_id"), table_name="admin_audit_logs")
    op.drop_table("admin_audit_logs")
    op.drop_table("users")
    op.drop_table("job_categories")
    op.drop_table("cities")
