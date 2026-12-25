"""Add TruthLens 2.5 Live News Source Management, Continuous Processing, SSE Events & Community Signal tables.

Revision ID: 0005_v25_live_news_and_community_signal
Revises: 0004_v24_narrative_and_dna
Create Date: 2026-12-25
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_v25_live_news_and_community_signal"
down_revision = "0004_v24_narrative_and_dna"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "news_sources",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("url", sa.Text, unique=True, nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("source_category", sa.String(64), nullable=False),
        sa.Column("jurisdiction", sa.String(128), nullable=True),
        sa.Column("is_active", sa.Integer, nullable=False, server_default="1"),
        sa.Column("poll_interval_seconds", sa.Integer, nullable=False, server_default="300"),
        sa.Column("health_state", sa.String(32), nullable=False, server_default="HEALTHY"),
        sa.Column("last_attempted_at", sa.String(64), nullable=True),
        sa.Column("last_succeeded_at", sa.String(64), nullable=True),
        sa.Column("articles_retrieved_total", sa.Integer, nullable=False, server_default="0"),
        sa.Column("consecutive_failures", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_http_status", sa.Integer, nullable=True),
        sa.Column("last_error", sa.Text, nullable=True),
        sa.Column("etag", sa.String(255), nullable=True),
        sa.Column("last_modified", sa.String(128), nullable=True),
        sa.Column("created_at", sa.String(64), nullable=False),
        sa.Column("updated_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_news_sources_active", "news_sources", ["is_active", "health_state"], unique=False)

    op.create_table(
        "source_health_history",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("source_id", sa.String(64), sa.ForeignKey("news_sources.id", ondelete="CASCADE"), nullable=False),
        sa.Column("attempted_at", sa.String(64), nullable=False),
        sa.Column("health_state", sa.String(32), nullable=False),
        sa.Column("http_status", sa.Integer, nullable=True),
        sa.Column("articles_new", sa.Integer, nullable=False, server_default="0"),
        sa.Column("articles_updated", sa.Integer, nullable=False, server_default="0"),
        sa.Column("error_detail", sa.Text, nullable=True),
        sa.Column("latency_ms", sa.Float, nullable=True),
    )
    op.create_index("ix_source_health_hist_src", "source_health_history", ["source_id", "attempted_at"], unique=False)

    op.create_table(
        "live_article_processing",
        sa.Column("article_id", sa.String(64), sa.ForeignKey("live_news_items.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("processing_status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("attempts", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text, nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("claims_json", sa.Text, nullable=False, server_default="[]"),
        sa.Column("db_verification_verdict", sa.String(64), nullable=True),
        sa.Column("db_verification_json", sa.Text, nullable=True),
        sa.Column("dna_dependencies_json", sa.Text, nullable=True),
        sa.Column("community_matches_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("processed_at", sa.String(64), nullable=True),
        sa.Column("updated_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_live_proc_status", "live_article_processing", ["processing_status", "updated_at"], unique=False)

    op.create_table(
        "live_events",
        sa.Column("seq", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("id", sa.String(64), unique=True, nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("scope", sa.String(32), nullable=False, server_default="public"),
        sa.Column("payload_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_live_events_created", "live_events", ["created_at"], unique=False)

    op.create_table(
        "community_reports",
        sa.Column("public_report_id", sa.String(64), primary_key=True),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("normalized_search_text", sa.Text, nullable=False),
        sa.Column("approximate_location", sa.String(255), nullable=False),
        sa.Column("event_occurred_at", sa.String(64), nullable=True),
        sa.Column("submitted_at", sa.String(64), nullable=False),
        sa.Column("status", sa.String(64), nullable=False, server_default="UNVERIFIED_COMMUNITY_REPORT"),
        sa.Column("public_summary_redacted", sa.Text, nullable=False),
        sa.Column("is_public_summary_approved", sa.Integer, nullable=False, server_default="0"),
        sa.Column("abuse_flags_json", sa.Text, nullable=False, server_default="[]"),
        sa.Column("retention_expires_at", sa.String(64), nullable=False),
        sa.Column("is_deleted", sa.Integer, nullable=False, server_default="0"),
        sa.Column("updated_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_comm_reports_status", "community_reports", ["status", "submitted_at"], unique=False)
    op.create_index("ix_comm_reports_lang", "community_reports", ["language"], unique=False)

    op.create_table(
        "community_report_private_meta",
        sa.Column("report_id", sa.String(64), sa.ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), primary_key=True),
        sa.Column("protected_exact_location", sa.Text, nullable=True),
        sa.Column("optional_contact", sa.Text, nullable=True),
        sa.Column("additional_observations", sa.Text, nullable=True),
        sa.Column("location_consent", sa.Integer, nullable=False, server_default="0"),
        sa.Column("receipt_token_hash", sa.String(128), nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )

    op.create_table(
        "community_attachments",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("report_id", sa.String(64), sa.ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), nullable=False),
        sa.Column("original_filename_safe", sa.String(255), nullable=False),
        sa.Column("media_type", sa.String(32), nullable=False),
        sa.Column("mime_type", sa.String(128), nullable=False),
        sa.Column("size_bytes", sa.Integer, nullable=False),
        sa.Column("sha256_hash", sa.String(64), nullable=False),
        sa.Column("restricted_storage_path", sa.Text, nullable=False),
        sa.Column("redacted_storage_path", sa.Text, nullable=True),
        sa.Column("exif_stripped", sa.Integer, nullable=False, server_default="0"),
        sa.Column("scan_status", sa.String(64), nullable=False, server_default="validated_safe_format"),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_comm_attach_report", "community_attachments", ["report_id"], unique=False)

    op.create_table(
        "community_report_reviews",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("report_id", sa.String(64), sa.ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), nullable=False),
        sa.Column("reviewer_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("reviewer_name", sa.String(128), nullable=False),
        sa.Column("previous_status", sa.String(64), nullable=False),
        sa.Column("new_status", sa.String(64), nullable=False),
        sa.Column("abuse_flag", sa.String(64), nullable=True),
        sa.Column("notes", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_comm_reviews_report", "community_report_reviews", ["report_id", "created_at"], unique=False)

    op.create_table(
        "community_news_matches",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("report_id", sa.String(64), sa.ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), nullable=False),
        sa.Column("article_id", sa.String(64), sa.ForeignKey("live_news_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relationship_type", sa.String(64), nullable=False, server_default="COMMUNITY_REPORT_TO_NEWS_MATCH"),
        sa.Column("matching_factors_json", sa.Text, nullable=False),
        sa.Column("matching_evidence_json", sa.Text, nullable=False),
        sa.Column("differences_json", sa.Text, nullable=False),
        sa.Column("reported_before_article_published", sa.Integer, nullable=True),
        sa.Column("temporal_summary", sa.Text, nullable=False),
        sa.Column("review_status", sa.String(64), nullable=False, server_default="pending_review"),
        sa.Column("reviewed_by", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("review_notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.String(64), nullable=False),
        sa.Column("updated_at", sa.String(64), nullable=False),
        sa.UniqueConstraint("report_id", "article_id", name="uq_comm_match_report_article"),
    )
    op.create_index("ix_comm_matches_report", "community_news_matches", ["report_id"], unique=False)
    op.create_index("ix_comm_matches_article", "community_news_matches", ["article_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_comm_matches_article", table_name="community_news_matches")
    op.drop_index("ix_comm_matches_report", table_name="community_news_matches")
    op.drop_table("community_news_matches")
    op.drop_index("ix_comm_reviews_report", table_name="community_report_reviews")
    op.drop_table("community_report_reviews")
    op.drop_index("ix_comm_attach_report", table_name="community_attachments")
    op.drop_table("community_attachments")
    op.drop_table("community_report_private_meta")
    op.drop_index("ix_comm_reports_lang", table_name="community_reports")
    op.drop_index("ix_comm_reports_status", table_name="community_reports")
    op.drop_table("community_reports")
    op.drop_index("ix_live_events_created", table_name="live_events")
    op.drop_table("live_events")
    op.drop_index("ix_live_proc_status", table_name="live_article_processing")
    op.drop_table("live_article_processing")
    op.drop_index("ix_source_health_hist_src", table_name="source_health_history")
    op.drop_table("source_health_history")
    op.drop_index("ix_news_sources_active", table_name="news_sources")
    op.drop_table("news_sources")
