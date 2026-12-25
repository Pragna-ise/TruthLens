"""Add TruthLens 2.1 intelligence tables: live_news_items, deepfake_analyses, emotion_analyses.

Revision ID: 0002_v21_intelligence_tables
Revises: 0001_initial_schema
Create Date: 2026-12-23
"""

from alembic import op
import sqlalchemy as sa

revision = "0002_v21_intelligence_tables"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "live_news_items",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("provider_id", sa.String(64), nullable=False),
        sa.Column("publisher", sa.String(255), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("source_url", sa.Text, nullable=False),
        sa.Column("thumbnail_url", sa.Text),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("category", sa.String(64), nullable=False),
        sa.Column("source_category", sa.String(64), nullable=False),
        sa.Column("jurisdiction", sa.String(128)),
        sa.Column("published_at", sa.String(64)),
        sa.Column("retrieved_at", sa.String(64), nullable=False),
        sa.Column("entities_json", sa.Text, nullable=False),
        sa.Column("emotion_summary_json", sa.Text, nullable=False),
        sa.Column("verification_status", sa.String(64), nullable=False, server_default="UNVERIFIED_FEED_ITEM"),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("investigations.id", ondelete="SET NULL")),
    )
    op.create_table(
        "deepfake_analyses",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("modality", sa.String(32), nullable=False),
        sa.Column("filename", sa.String(255), nullable=False),
        sa.Column("verdict", sa.String(64), nullable=False),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("anomaly_count", sa.Integer, nullable=False, server_default="0"),
        sa.Column("model_version", sa.String(64), nullable=False),
        sa.Column("result_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_table(
        "emotion_analyses",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("modalities_json", sa.Text, nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("dominant_emotion", sa.String(32), nullable=False),
        sa.Column("distribution_json", sa.Text, nullable=False),
        sa.Column("result_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("emotion_analyses")
    op.drop_table("deepfake_analyses")
    op.drop_table("live_news_items")
