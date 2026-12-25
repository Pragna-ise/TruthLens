"""Add TruthLens 2.4 shared tables for Narrative Evolution Intelligence & Information DNA.

Revision ID: 0004_v24_narrative_and_dna
Revises: 0003_v23_indexes
Create Date: 2026-12-25
"""

from alembic import op
import sqlalchemy as sa

revision = "0004_v24_narrative_and_dna"
down_revision = "0003_v23_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "narrative_investigations",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("user_id", sa.String(64), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("mode", sa.String(32), nullable=False, server_default="narrative"),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("event_description", sa.Text, nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="completed"),
        sa.Column("summary_json", sa.Text, nullable=False),
        sa.Column("full_payload_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
        sa.Column("updated_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_narr_inv_user_created", "narrative_investigations", ["user_id", "created_at"], unique=False)
    op.create_index("ix_narr_inv_mode", "narrative_investigations", ["mode"], unique=False)

    op.create_table(
        "narrative_events",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("cluster_label", sa.Text, nullable=False),
        sa.Column("canonical_entities_json", sa.Text, nullable=False),
        sa.Column("event_date_range", sa.String(128), nullable=True),
        sa.Column("location", sa.String(128), nullable=True),
        sa.Column("user_corrected", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_narr_events_inv", "narrative_events", ["investigation_id"], unique=False)

    op.create_table(
        "narrative_articles",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_id", sa.String(64), sa.ForeignKey("narrative_events.id", ondelete="SET NULL"), nullable=True),
        sa.Column("live_news_id", sa.String(64), sa.ForeignKey("live_news_items.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("publisher", sa.String(255), nullable=False),
        sa.Column("source_url", sa.Text, nullable=True),
        sa.Column("canonical_url", sa.Text, nullable=True),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("raw_text", sa.Text, nullable=False),
        sa.Column("published_at", sa.String(64), nullable=True),
        sa.Column("updated_at", sa.String(64), nullable=True),
        sa.Column("retrieved_at", sa.String(64), nullable=False),
        sa.Column("timestamp_provenance", sa.String(64), nullable=False, server_default="retrieval_only"),
        sa.Column("source_type", sa.String(64), nullable=False, server_default="news_article"),
        sa.Column("agency_attribution", sa.String(128), nullable=True),
        sa.Column("citations_json", sa.Text, nullable=False),
        sa.Column("quotes_json", sa.Text, nullable=False),
    )
    op.create_index("ix_narr_articles_inv", "narrative_articles", ["investigation_id"], unique=False)
    op.create_index("ix_narr_articles_event", "narrative_articles", ["event_id"], unique=False)

    op.create_table(
        "narrative_claims",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("article_id", sa.String(64), sa.ForeignKey("narrative_articles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_id", sa.String(64), sa.ForeignKey("narrative_events.id", ondelete="SET NULL"), nullable=True),
        sa.Column("subject", sa.Text, nullable=True),
        sa.Column("predicate", sa.String(128), nullable=True),
        sa.Column("object_text", sa.Text, nullable=True),
        sa.Column("quantity_value", sa.Float, nullable=True),
        sa.Column("quantity_unit", sa.String(64), nullable=True),
        sa.Column("normalized_value", sa.Float, nullable=True),
        sa.Column("claim_date", sa.String(64), nullable=True),
        sa.Column("reporting_period", sa.String(128), nullable=True),
        sa.Column("location", sa.String(128), nullable=True),
        sa.Column("entities_json", sa.Text, nullable=False),
        sa.Column("modality", sa.String(32), nullable=False, server_default="asserted"),
        sa.Column("original_sentence", sa.Text, nullable=False),
        sa.Column("language", sa.String(32), nullable=False),
        sa.Column("evolution_status", sa.String(64), nullable=False, server_default="unverified"),
        sa.Column("verification_verdict", sa.String(64), nullable=True),
    )
    op.create_index("ix_narr_claims_inv", "narrative_claims", ["investigation_id"], unique=False)
    op.create_index("ix_narr_claims_article", "narrative_claims", ["article_id"], unique=False)

    op.create_table(
        "narrative_relationships",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relation_domain", sa.String(64), nullable=False),
        sa.Column("source_node_id", sa.String(64), nullable=False),
        sa.Column("target_node_id", sa.String(64), nullable=False),
        sa.Column("relationship_type", sa.String(64), nullable=False),
        sa.Column("explanation", sa.Text, nullable=False),
        sa.Column("evidence_json", sa.Text, nullable=False),
        sa.Column("created_at", sa.String(64), nullable=False),
    )
    op.create_index("ix_narr_rel_inv", "narrative_relationships", ["investigation_id"], unique=False)
    op.create_index("ix_narr_rel_domain", "narrative_relationships", ["relation_domain"], unique=False)

    op.create_table(
        "narrative_timeline_events",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("investigation_id", sa.String(64), sa.ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("timestamp_value", sa.String(64), nullable=True),
        sa.Column("timestamp_type", sa.String(64), nullable=False),
        sa.Column("source_article_id", sa.String(64), sa.ForeignKey("narrative_articles.id", ondelete="SET NULL"), nullable=True),
        sa.Column("source_url", sa.Text, nullable=True),
        sa.Column("publisher", sa.String(255), nullable=True),
        sa.Column("language", sa.String(32), nullable=True),
        sa.Column("summary", sa.Text, nullable=False),
        sa.Column("details_json", sa.Text, nullable=False),
    )
    op.create_index("ix_narr_timeline_inv", "narrative_timeline_events", ["investigation_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_narr_timeline_inv", table_name="narrative_timeline_events")
    op.drop_table("narrative_timeline_events")
    op.drop_index("ix_narr_rel_domain", table_name="narrative_relationships")
    op.drop_index("ix_narr_rel_inv", table_name="narrative_relationships")
    op.drop_table("narrative_relationships")
    op.drop_index("ix_narr_claims_article", table_name="narrative_claims")
    op.drop_index("ix_narr_claims_inv", table_name="narrative_claims")
    op.drop_table("narrative_claims")
    op.drop_index("ix_narr_articles_event", table_name="narrative_articles")
    op.drop_index("ix_narr_articles_inv", table_name="narrative_articles")
    op.drop_table("narrative_articles")
    op.drop_index("ix_narr_events_inv", table_name="narrative_events")
    op.drop_table("narrative_events")
    op.drop_index("ix_narr_inv_mode", table_name="narrative_investigations")
    op.drop_index("ix_narr_inv_user_created", table_name="narrative_investigations")
    op.drop_table("narrative_investigations")
