"""Initial schema for LifeInbox AI."""

from alembic import op
import sqlalchemy as sa

revision = "20260705_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_index("ix_users_role", "users", ["role"], unique=False)
    op.create_index("ix_users_username", "users", ["username"], unique=False)

    op.create_table(
        "inbox_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("raw_content", sa.Text(), nullable=False),
        sa.Column("source_type", sa.String(length=50), nullable=False),
        sa.Column("item_type", sa.String(length=50), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="processing"),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_inbox_items_user_id", "inbox_items", ["user_id"], unique=False)
    op.create_index("ix_inbox_items_title", "inbox_items", ["title"], unique=False)
    op.create_index("ix_inbox_items_source_type", "inbox_items", ["source_type"], unique=False)
    op.create_index("ix_inbox_items_item_type", "inbox_items", ["item_type"], unique=False)
    op.create_index("ix_inbox_items_status", "inbox_items", ["status"], unique=False)
    op.create_index("ix_inbox_items_priority", "inbox_items", ["priority"], unique=False)
    op.create_index("ix_inbox_items_occurred_at", "inbox_items", ["occurred_at"], unique=False)
    op.create_index("ix_inbox_items_due_at", "inbox_items", ["due_at"], unique=False)

    op.create_table(
        "inbox_attachments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("inbox_items.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("stored_filename", sa.String(length=255), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("file_type", sa.String(length=20), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("parse_status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("extracted_text", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_inbox_attachments_item_id", "inbox_attachments", ["item_id"], unique=False)
    op.create_index("ix_inbox_attachments_user_id", "inbox_attachments", ["user_id"], unique=False)
    op.create_index("ix_inbox_attachments_stored_filename", "inbox_attachments", ["stored_filename"], unique=True)
    op.create_index("ix_inbox_attachments_file_type", "inbox_attachments", ["file_type"], unique=False)
    op.create_index("ix_inbox_attachments_parse_status", "inbox_attachments", ["parse_status"], unique=False)

    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("color", sa.String(length=20), nullable=False, server_default="#409EFF"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.UniqueConstraint("user_id", "name", name="uq_tags_user_name"),
    )
    op.create_index("ix_tags_user_id", "tags", ["user_id"], unique=False)
    op.create_index("ix_tags_name", "tags", ["name"], unique=False)

    op.create_table(
        "item_tags",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("inbox_items.id"), nullable=False),
        sa.Column("tag_id", sa.Integer(), sa.ForeignKey("tags.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.UniqueConstraint("item_id", "tag_id", name="uq_item_tags_item_tag"),
    )
    op.create_index("ix_item_tags_item_id", "item_tags", ["item_id"], unique=False)
    op.create_index("ix_item_tags_tag_id", "item_tags", ["tag_id"], unique=False)

    op.create_table(
        "vector_documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("inbox_items.id"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("vector_id", sa.String(length=255), nullable=False),
        sa.Column("embedding_provider", sa.String(length=50), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_vector_documents_user_id", "vector_documents", ["user_id"], unique=False)
    op.create_index("ix_vector_documents_item_id", "vector_documents", ["item_id"], unique=False)
    op.create_index("ix_vector_documents_vector_id", "vector_documents", ["vector_id"], unique=True)
    op.create_index("ix_vector_documents_embedding_provider", "vector_documents", ["embedding_provider"], unique=False)

    op.create_table(
        "ai_jobs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("inbox_items.id"), nullable=False),
        sa.Column("task_id", sa.String(length=255), nullable=True),
        sa.Column("job_type", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_ai_jobs_user_id", "ai_jobs", ["user_id"], unique=False)
    op.create_index("ix_ai_jobs_item_id", "ai_jobs", ["item_id"], unique=False)
    op.create_index("ix_ai_jobs_task_id", "ai_jobs", ["task_id"], unique=False)
    op.create_index("ix_ai_jobs_job_type", "ai_jobs", ["job_type"], unique=False)
    op.create_index("ix_ai_jobs_status", "ai_jobs", ["status"], unique=False)

    op.create_table(
        "inbox_ai_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("inbox_items.id"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("provider", sa.String(length=50), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("prompt_version", sa.String(length=50), nullable=False, server_default="v1"),
        sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("raw_response", sa.Text(), nullable=False),
        sa.Column("parsed_result", sa.JSON(), nullable=False),
        sa.Column("item_type", sa.String(length=50), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("priority", sa.String(length=20), nullable=False),
        sa.Column("entities_json", sa.JSON(), nullable=False),
        sa.Column("tags_json", sa.JSON(), nullable=False),
        sa.Column("risk_level", sa.String(length=20), nullable=False),
        sa.Column("risk_reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_inbox_ai_results_item_id", "inbox_ai_results", ["item_id"], unique=False)
    op.create_index("ix_inbox_ai_results_user_id", "inbox_ai_results", ["user_id"], unique=False)
    op.create_index("ix_inbox_ai_results_provider", "inbox_ai_results", ["provider"], unique=False)
    op.create_index("ix_inbox_ai_results_item_type", "inbox_ai_results", ["item_type"], unique=False)
    op.create_index("ix_inbox_ai_results_priority", "inbox_ai_results", ["priority"], unique=False)
    op.create_index("ix_inbox_ai_results_risk_level", "inbox_ai_results", ["risk_level"], unique=False)

    op.create_table(
        "reminders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("item_id", sa.Integer(), sa.ForeignKey("inbox_items.id"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("remind_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("remind_type", sa.String(length=50), nullable=False, server_default="other"),
        sa.Column("priority", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
    )
    op.create_index("ix_reminders_user_id", "reminders", ["user_id"], unique=False)
    op.create_index("ix_reminders_item_id", "reminders", ["item_id"], unique=False)
    op.create_index("ix_reminders_remind_at", "reminders", ["remind_at"], unique=False)
    op.create_index("ix_reminders_status", "reminders", ["status"], unique=False)
    op.create_index("ix_reminders_remind_type", "reminders", ["remind_type"], unique=False)
    op.create_index("ix_reminders_priority", "reminders", ["priority"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_vector_documents_embedding_provider", table_name="vector_documents")
    op.drop_index("ix_vector_documents_vector_id", table_name="vector_documents")
    op.drop_index("ix_vector_documents_item_id", table_name="vector_documents")
    op.drop_index("ix_vector_documents_user_id", table_name="vector_documents")
    op.drop_table("vector_documents")
    op.drop_index("ix_item_tags_tag_id", table_name="item_tags")
    op.drop_index("ix_item_tags_item_id", table_name="item_tags")
    op.drop_table("item_tags")
    op.drop_index("ix_tags_name", table_name="tags")
    op.drop_index("ix_tags_user_id", table_name="tags")
    op.drop_table("tags")
    op.drop_index("ix_ai_jobs_status", table_name="ai_jobs")
    op.drop_index("ix_ai_jobs_job_type", table_name="ai_jobs")
    op.drop_index("ix_ai_jobs_task_id", table_name="ai_jobs")
    op.drop_index("ix_ai_jobs_item_id", table_name="ai_jobs")
    op.drop_index("ix_ai_jobs_user_id", table_name="ai_jobs")
    op.drop_table("ai_jobs")
    op.drop_index("ix_inbox_ai_results_risk_level", table_name="inbox_ai_results")
    op.drop_index("ix_inbox_ai_results_priority", table_name="inbox_ai_results")
    op.drop_index("ix_inbox_ai_results_item_type", table_name="inbox_ai_results")
    op.drop_index("ix_inbox_ai_results_provider", table_name="inbox_ai_results")
    op.drop_index("ix_inbox_ai_results_user_id", table_name="inbox_ai_results")
    op.drop_index("ix_inbox_ai_results_item_id", table_name="inbox_ai_results")
    op.drop_table("inbox_ai_results")
    op.drop_index("ix_inbox_attachments_parse_status", table_name="inbox_attachments")
    op.drop_index("ix_inbox_attachments_file_type", table_name="inbox_attachments")
    op.drop_index("ix_inbox_attachments_stored_filename", table_name="inbox_attachments")
    op.drop_index("ix_inbox_attachments_user_id", table_name="inbox_attachments")
    op.drop_index("ix_inbox_attachments_item_id", table_name="inbox_attachments")
    op.drop_table("inbox_attachments")
    op.drop_index("ix_reminders_priority", table_name="reminders")
    op.drop_index("ix_reminders_remind_type", table_name="reminders")
    op.drop_index("ix_reminders_status", table_name="reminders")
    op.drop_index("ix_reminders_remind_at", table_name="reminders")
    op.drop_index("ix_reminders_item_id", table_name="reminders")
    op.drop_index("ix_reminders_user_id", table_name="reminders")
    op.drop_table("reminders")
    op.drop_index("ix_inbox_items_due_at", table_name="inbox_items")
    op.drop_index("ix_inbox_items_occurred_at", table_name="inbox_items")
    op.drop_index("ix_inbox_items_priority", table_name="inbox_items")
    op.drop_index("ix_inbox_items_status", table_name="inbox_items")
    op.drop_index("ix_inbox_items_item_type", table_name="inbox_items")
    op.drop_index("ix_inbox_items_source_type", table_name="inbox_items")
    op.drop_index("ix_inbox_items_title", table_name="inbox_items")
    op.drop_index("ix_inbox_items_user_id", table_name="inbox_items")
    op.drop_table("inbox_items")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_index("ix_users_role", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
