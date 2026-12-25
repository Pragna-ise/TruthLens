"""Add TruthLens 2.8 Per-Article Emotion Intelligence table (`article_emotion_analyses`).

Revision ID: 0007_add_article_emotion_analyses
Revises: 0006_v26_malware_scan_and_reliability
Create Date: 2026-12-25
"""

from alembic import op
import sqlalchemy as sa

revision = "0007_add_article_emotion_analyses"
down_revision = "0006_v26_malware_scan_and_reliability"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "article_emotion_analyses",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("article_id", sa.String(64), sa.ForeignKey("live_news_items.id", ondelete="CASCADE"), nullable=False),
        sa.Column("modality", sa.String(32), nullable=False, server_default="textual"),
        sa.Column("language", sa.String(32), nullable=False, server_default="unknown"),
        sa.Column("model_name", sa.String(128), nullable=False),
        sa.Column("model_version", sa.String(64), nullable=False),
        sa.Column("analysis_status", sa.String(32), nullable=False, server_default="pending"),
        sa.Column("dominant_emotion", sa.String(48), nullable=True),
        sa.Column("secondary_emotions_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("detected_emotions_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("sentiment", sa.String(32), nullable=True),
        sa.Column("intensity_band", sa.String(24), nullable=True),
        sa.Column("subjectivity_label", sa.String(32), nullable=True),
        sa.Column("headline_emotion_json", sa.Text(), nullable=True),
        sa.Column("body_emotion_json", sa.Text(), nullable=True),
        sa.Column("headline_body_diff_json", sa.Text(), nullable=True),
        sa.Column("scores_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("supporting_excerpts_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("sentence_progression_json", sa.Text(), nullable=True),
        sa.Column("media_timeline_json", sa.Text(), nullable=True),
        sa.Column("limitations_json", sa.Text(), nullable=False, server_default="[]"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("analyzed_at", sa.String(64), nullable=True),
        sa.Column("created_at", sa.String(64), nullable=False),
        sa.Column("updated_at", sa.String(64), nullable=False),
        sa.UniqueConstraint("article_id", "modality", name="uq_article_emotion_article_modality"),
    )
    op.create_index("idx_art_emo_article", "article_emotion_analyses", ["article_id"])
    op.create_index("idx_art_emo_status", "article_emotion_analyses", ["analysis_status"])
    op.create_index("idx_art_emo_dominant", "article_emotion_analyses", ["dominant_emotion"])


def downgrade() -> None:
    op.drop_index("idx_art_emo_dominant", table_name="article_emotion_analyses")
    op.drop_index("idx_art_emo_status", table_name="article_emotion_analyses")
    op.drop_index("idx_art_emo_article", table_name="article_emotion_analyses")
    op.drop_table("article_emotion_analyses")
