"""Add TruthLens 2.3 performance indexes without altering or deleting any existing user data.

Revision ID: 0003_v23_indexes
Revises: 0002_v21_intelligence_tables
Create Date: 2026-12-23
"""

from alembic import op

revision = "0003_v23_indexes"
down_revision = "0002_v21_intelligence_tables"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_investigations_user_created", "investigations", ["user_id", "created_at"], unique=False)
    op.create_index("ix_investigations_verdict", "investigations", ["overall_verdict"], unique=False)
    op.create_index("ix_claims_investigation_id", "claims", ["investigation_id"], unique=False)
    op.create_index("ix_evidence_passages_inv_id", "evidence_passages", ["investigation_id"], unique=False)
    op.create_index("ix_live_news_lang_pub", "live_news_items", ["language", "published_at"], unique=False)
    op.create_index("ix_processing_jobs_status_user", "processing_jobs", ["status", "user_id"], unique=False)
    op.create_index("ix_deepfake_user_created", "deepfake_analyses", ["user_id", "created_at"], unique=False)
    op.create_index("ix_emotion_user_created", "emotion_analyses", ["user_id", "created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_emotion_user_created", table_name="emotion_analyses")
    op.drop_index("ix_deepfake_user_created", table_name="deepfake_analyses")
    op.drop_index("ix_processing_jobs_status_user", table_name="processing_jobs")
    op.drop_index("ix_live_news_lang_pub", table_name="live_news_items")
    op.drop_index("ix_evidence_passages_inv_id", table_name="evidence_passages")
    op.drop_index("ix_claims_investigation_id", table_name="claims")
    op.drop_index("ix_investigations_verdict", table_name="investigations")
    op.drop_index("ix_investigations_user_created", table_name="investigations")
