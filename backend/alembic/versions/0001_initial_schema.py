"""Initial 11-table TruthLens 2.0 relational schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-23
"""

from alembic import op
import sqlalchemy as sa

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("password_hash", sa.Text, nullable=False),
        sa.Column("role", sa.String(32), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Integer, nullable=False, server_default="1"),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "investigations",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("input_type", sa.String(32), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("original_input", sa.Text, nullable=False),
        sa.Column("source_url", sa.Text),
        sa.Column("detected_language", sa.String(32), nullable=False),
        sa.Column("requested_language", sa.String(32), nullable=False),
        sa.Column("overall_verdict", sa.String(64), nullable=False),
        sa.Column("reasoning_summary", sa.Text, nullable=False),
        sa.Column("engine_version", sa.String(64), nullable=False),
        sa.Column("model_status_json", sa.Text, nullable=False),
        sa.Column("full_payload_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "claims",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("claim_index", sa.Integer, nullable=False),
        sa.Column("claim_text", sa.Text, nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("statement_type", sa.String(32), nullable=False),
        sa.Column("is_checkable", sa.Integer, nullable=False),
        sa.Column("entities_json", sa.Text, nullable=False),
    )
    op.create_table(
        "evidence_sources",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("publisher", sa.String(255), nullable=False),
        sa.Column("source_url", sa.Text),
        sa.Column("source_category", sa.String(64), nullable=False),
        sa.Column("jurisdiction", sa.String(128)),
        sa.Column("first_seen_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "evidence_passages",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("claim_id", sa.String(64), sa.ForeignKey("claims.id", ondelete="CASCADE")),
        sa.Column("source_id", sa.String(64), sa.ForeignKey("evidence_sources.id", ondelete="SET NULL")),
        sa.Column("passage_ref", sa.String(128), nullable=False),
        sa.Column("excerpt", sa.Text, nullable=False),
        sa.Column("publication_date", sa.String(64)),
        sa.Column("retrieval_date", sa.String(64), nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("stance", sa.String(32), nullable=False),
        sa.Column("relevance_score", sa.Float, nullable=False),
        sa.Column("is_independent", sa.Integer, nullable=False, server_default="1"),
        sa.Column("lineage_cluster_id", sa.String(64)),
    )
    op.create_table(
        "verdicts",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("claim_id", sa.String(64), sa.ForeignKey("claims.id", ondelete="CASCADE")),
        sa.Column("verdict_label", sa.String(64), nullable=False),
        sa.Column("sufficiency_level", sa.String(32), nullable=False),
        sa.Column("abstained", sa.Integer, nullable=False, server_default="0"),
        sa.Column("reasoning_summary", sa.Text, nullable=False),
        sa.Column("limitations_json", sa.Text, nullable=False),
        sa.Column("model_provenance_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "uploaded_media",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="SET NULL")),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("modality", sa.String(32), nullable=False),
        sa.Column("original_filename", sa.String(255), nullable=False),
        sa.Column("stored_filename", sa.String(255), nullable=False),
        sa.Column("mime_type", sa.String(128), nullable=False),
        sa.Column("size_bytes", sa.Integer, nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("metadata_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "processing_jobs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("job_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("media_id", sa.String(64), sa.ForeignKey("uploaded_media.id", ondelete="SET NULL")),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="SET NULL")),
        sa.Column("result_json", sa.Text),
        sa.Column("error_message", sa.Text),
        sa.Column("created_at", sa.String(64), nullable=False),
        sa.Column("updated_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "reports",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("share_token", sa.String(64), nullable=False, unique=True),
        sa.Column("format", sa.String(16), nullable=False, server_default="json"),
        sa.Column("report_snapshot_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "human_reviews",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewer_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("reviewer_name", sa.String(128), nullable=False),
        sa.Column("assessed_verdict", sa.String(64), nullable=False),
        sa.Column("notes", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "audit_logs",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("actor_id", sa.String(64)),
        sa.Column("action", sa.String(64), nullable=False),
        sa.Column("resource_type", sa.String(64), nullable=False),
        sa.Column("resource_id", sa.String(64)),
        sa.Column("details_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )


def downgrade() -> None:
    for tbl in (
        "audit_logs", "human_reviews", "reports", "processing_jobs", "uploaded_media",
        "verdicts", "evidence_passages", "evidence_sources", "claims", "investigations", "users",
    ):
        op.drop_table(tbl)
