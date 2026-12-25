"""
TruthLens 2.0 SQLAlchemy ORM Models (PostgreSQL / SQLite Production Schema)
---------------------------------------------------------------------------
Matches the exact 11-table relational schema managed by Alembic in `backend/alembic/`.
Used directly when SQLAlchemy + PostgreSQL (`postgresql+psycopg2://...`) are deployed.
"""

from __future__ import annotations

try:
    from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text
    from sqlalchemy.orm import declarative_base

    Base = declarative_base()

    class User(Base):
        __tablename__ = "users"
        id = Column(String(64), primary_key=True)
        email = Column(String(255), unique=True, nullable=False, index=True)
        full_name = Column(String(255), nullable=False)
        password_hash = Column(Text, nullable=False)
        role = Column(String(32), nullable=False, default="user")
        is_active = Column(Integer, nullable=False, default=1)
        created_at = Column(String(64), nullable=False)

    class Investigation(Base):
        __tablename__ = "investigations"
        id = Column(String(64), primary_key=True)
        user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        input_type = Column(String(32), nullable=False)
        title = Column(Text, nullable=False)
        original_input = Column(Text, nullable=False)
        source_url = Column(Text, nullable=True)
        detected_language = Column(String(32), nullable=False, index=True)
        requested_language = Column(String(32), nullable=False)
        overall_verdict = Column(String(64), nullable=False, index=True)
        reasoning_summary = Column(Text, nullable=False)
        engine_version = Column(String(64), nullable=False)
        model_status_json = Column(Text, nullable=False)
        full_payload_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False, index=True)

    class Claim(Base):
        __tablename__ = "claims"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        claim_index = Column(Integer, nullable=False)
        claim_text = Column(Text, nullable=False)
        language = Column(String(32), nullable=False)
        statement_type = Column(String(32), nullable=False)
        is_checkable = Column(Integer, nullable=False)
        entities_json = Column(Text, nullable=False)

    class EvidenceSource(Base):
        __tablename__ = "evidence_sources"
        id = Column(String(64), primary_key=True)
        publisher = Column(String(255), nullable=False)
        source_url = Column(Text, nullable=True)
        source_category = Column(String(64), nullable=False)
        jurisdiction = Column(String(128), nullable=True)
        first_seen_at = Column(String(64), nullable=False)

    class EvidencePassage(Base):
        __tablename__ = "evidence_passages"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        claim_id = Column(String(64), ForeignKey("claims.id", ondelete="CASCADE"), nullable=True)
        source_id = Column(String(64), ForeignKey("evidence_sources.id", ondelete="SET NULL"), nullable=True)
        passage_ref = Column(String(128), nullable=False)
        excerpt = Column(Text, nullable=False)
        publication_date = Column(String(64), nullable=True)
        retrieval_date = Column(String(64), nullable=False)
        language = Column(String(32), nullable=False)
        stance = Column(String(32), nullable=False)
        relevance_score = Column(Float, nullable=False)
        is_independent = Column(Integer, nullable=False, default=1)
        lineage_cluster_id = Column(String(64), nullable=True)

    class Verdict(Base):
        __tablename__ = "verdicts"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        claim_id = Column(String(64), ForeignKey("claims.id", ondelete="CASCADE"), nullable=True)
        verdict_label = Column(String(64), nullable=False)
        sufficiency_level = Column(String(32), nullable=False)
        abstained = Column(Integer, nullable=False, default=0)
        reasoning_summary = Column(Text, nullable=False)
        limitations_json = Column(Text, nullable=False)
        model_provenance_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False)

    class UploadedMedia(Base):
        __tablename__ = "uploaded_media"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="SET NULL"), nullable=True)
        user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        modality = Column(String(32), nullable=False)
        original_filename = Column(String(255), nullable=False)
        stored_filename = Column(String(255), nullable=False)
        mime_type = Column(String(128), nullable=False)
        size_bytes = Column(Integer, nullable=False)
        sha256 = Column(String(64), nullable=False)
        metadata_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False)

    class ProcessingJob(Base):
        __tablename__ = "processing_jobs"
        id = Column(String(64), primary_key=True)
        user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        job_type = Column(String(32), nullable=False)
        status = Column(String(32), nullable=False, index=True)
        media_id = Column(String(64), ForeignKey("uploaded_media.id", ondelete="SET NULL"), nullable=True)
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="SET NULL"), nullable=True)
        result_json = Column(Text, nullable=True)
        error_message = Column(Text, nullable=True)
        created_at = Column(String(64), nullable=False)
        updated_at = Column(String(64), nullable=False)

    class Report(Base):
        __tablename__ = "reports"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False)
        share_token = Column(String(64), unique=True, nullable=False, index=True)
        format = Column(String(16), nullable=False, default="json")
        report_snapshot_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False)

    class HumanReview(Base):
        __tablename__ = "human_reviews"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        reviewer_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        reviewer_name = Column(String(128), nullable=False)
        assessed_verdict = Column(String(64), nullable=False)
        notes = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False)

    class AuditLog(Base):
        __tablename__ = "audit_logs"
        id = Column(String(64), primary_key=True)
        actor_id = Column(String(64), nullable=True)
        action = Column(String(64), nullable=False)
        resource_type = Column(String(64), nullable=False)
        resource_id = Column(String(64), nullable=True)
        details_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False, index=True)

    class LiveNewsItem(Base):
        __tablename__ = "live_news_items"
        id = Column(String(64), primary_key=True)
        provider_id = Column(String(64), nullable=False)
        publisher = Column(String(255), nullable=False)
        title = Column(Text, nullable=False)
        summary = Column(Text, nullable=False)
        source_url = Column(Text, nullable=False)
        thumbnail_url = Column(Text, nullable=True)
        language = Column(String(32), nullable=False, index=True)
        category = Column(String(64), nullable=False, index=True)
        source_category = Column(String(64), nullable=False)
        jurisdiction = Column(String(128), nullable=True)
        published_at = Column(String(64), nullable=True, index=True)
        retrieved_at = Column(String(64), nullable=False)
        entities_json = Column(Text, nullable=False)
        emotion_summary_json = Column(Text, nullable=False)
        verification_status = Column(String(64), nullable=False, default="UNVERIFIED_FEED_ITEM")
        investigation_id = Column(String(64), ForeignKey("investigations.id", ondelete="SET NULL"), nullable=True)

    class DeepfakeAnalysis(Base):
        __tablename__ = "deepfake_analyses"
        id = Column(String(64), primary_key=True)
        user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        modality = Column(String(32), nullable=False)
        filename = Column(String(255), nullable=False)
        verdict = Column(String(64), nullable=False)
        summary = Column(Text, nullable=False)
        anomaly_count = Column(Integer, nullable=False, default=0)
        model_version = Column(String(64), nullable=False)
        result_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False, index=True)

    class EmotionAnalysis(Base):
        __tablename__ = "emotion_analyses"
        id = Column(String(64), primary_key=True)
        user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        title = Column(Text, nullable=False)
        modalities_json = Column(Text, nullable=False)
        language = Column(String(32), nullable=False)
        dominant_emotion = Column(String(32), nullable=False)
        distribution_json = Column(Text, nullable=False)
        result_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False, index=True)

    class NarrativeInvestigation(Base):
        __tablename__ = "narrative_investigations"
        id = Column(String(64), primary_key=True)
        user_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
        mode = Column(String(32), nullable=False, default="narrative", index=True)
        title = Column(Text, nullable=False)
        event_description = Column(Text, nullable=False)
        status = Column(String(32), nullable=False, default="completed")
        summary_json = Column(Text, nullable=False)
        full_payload_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False, index=True)
        updated_at = Column(String(64), nullable=False)

    class NarrativeEvent(Base):
        __tablename__ = "narrative_events"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        cluster_label = Column(Text, nullable=False)
        canonical_entities_json = Column(Text, nullable=False)
        event_date_range = Column(String(128), nullable=True)
        location = Column(String(128), nullable=True)
        user_corrected = Column(Integer, nullable=False, default=0)
        created_at = Column(String(64), nullable=False)

    class NarrativeArticle(Base):
        __tablename__ = "narrative_articles"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        event_id = Column(String(64), ForeignKey("narrative_events.id", ondelete="SET NULL"), nullable=True, index=True)
        live_news_id = Column(String(64), ForeignKey("live_news_items.id", ondelete="SET NULL"), nullable=True)
        title = Column(Text, nullable=False)
        publisher = Column(String(255), nullable=False)
        source_url = Column(Text, nullable=True)
        canonical_url = Column(Text, nullable=True)
        language = Column(String(32), nullable=False)
        raw_text = Column(Text, nullable=False)
        published_at = Column(String(64), nullable=True)
        updated_at = Column(String(64), nullable=True)
        retrieved_at = Column(String(64), nullable=False)
        timestamp_provenance = Column(String(64), nullable=False, default="retrieval_only")
        source_type = Column(String(64), nullable=False, default="news_article")
        agency_attribution = Column(String(128), nullable=True)
        citations_json = Column(Text, nullable=False)
        quotes_json = Column(Text, nullable=False)

    class NarrativeClaim(Base):
        __tablename__ = "narrative_claims"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        article_id = Column(String(64), ForeignKey("narrative_articles.id", ondelete="CASCADE"), nullable=False, index=True)
        event_id = Column(String(64), ForeignKey("narrative_events.id", ondelete="SET NULL"), nullable=True)
        subject = Column(Text, nullable=True)
        predicate = Column(String(128), nullable=True)
        object_text = Column(Text, nullable=True)
        quantity_value = Column(Float, nullable=True)
        quantity_unit = Column(String(64), nullable=True)
        normalized_value = Column(Float, nullable=True)
        claim_date = Column(String(64), nullable=True)
        reporting_period = Column(String(128), nullable=True)
        location = Column(String(128), nullable=True)
        entities_json = Column(Text, nullable=False)
        modality = Column(String(32), nullable=False, default="asserted")
        original_sentence = Column(Text, nullable=False)
        language = Column(String(32), nullable=False)
        evolution_status = Column(String(64), nullable=False, default="unverified")
        verification_verdict = Column(String(64), nullable=True)

    class NarrativeRelationship(Base):
        __tablename__ = "narrative_relationships"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        relation_domain = Column(String(64), nullable=False, index=True)
        source_node_id = Column(String(64), nullable=False)
        target_node_id = Column(String(64), nullable=False)
        relationship_type = Column(String(64), nullable=False)
        explanation = Column(Text, nullable=False)
        evidence_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False)

    class NarrativeTimelineEvent(Base):
        __tablename__ = "narrative_timeline_events"
        id = Column(String(64), primary_key=True)
        investigation_id = Column(String(64), ForeignKey("narrative_investigations.id", ondelete="CASCADE"), nullable=False, index=True)
        event_type = Column(String(64), nullable=False)
        timestamp_value = Column(String(64), nullable=True)
        timestamp_type = Column(String(64), nullable=False)
        source_article_id = Column(String(64), ForeignKey("narrative_articles.id", ondelete="SET NULL"), nullable=True)
        source_url = Column(Text, nullable=True)
        publisher = Column(String(255), nullable=True)
        language = Column(String(32), nullable=True)
        summary = Column(Text, nullable=False)
        details_json = Column(Text, nullable=False)

    class NewsSource(Base):
        __tablename__ = "news_sources"
        id = Column(String(64), primary_key=True)
        name = Column(String(255), nullable=False)
        url = Column(Text, unique=True, nullable=False)
        language = Column(String(32), nullable=False)
        category = Column(String(64), nullable=False)
        source_category = Column(String(64), nullable=False)
        jurisdiction = Column(String(128), nullable=True)
        is_active = Column(Integer, nullable=False, default=1)
        poll_interval_seconds = Column(Integer, nullable=False, default=300)
        health_state = Column(String(32), nullable=False, default="HEALTHY")
        last_attempted_at = Column(String(64), nullable=True)
        last_succeeded_at = Column(String(64), nullable=True)
        articles_retrieved_total = Column(Integer, nullable=False, default=0)
        consecutive_failures = Column(Integer, nullable=False, default=0)
        last_http_status = Column(Integer, nullable=True)
        last_error = Column(Text, nullable=True)
        etag = Column(String(255), nullable=True)
        last_modified = Column(String(128), nullable=True)
        created_at = Column(String(64), nullable=False)
        updated_at = Column(String(64), nullable=False)

    class SourceHealthHistory(Base):
        __tablename__ = "source_health_history"
        id = Column(String(64), primary_key=True)
        source_id = Column(String(64), ForeignKey("news_sources.id", ondelete="CASCADE"), nullable=False, index=True)
        attempted_at = Column(String(64), nullable=False)
        health_state = Column(String(32), nullable=False)
        http_status = Column(Integer, nullable=True)
        articles_new = Column(Integer, nullable=False, default=0)
        articles_updated = Column(Integer, nullable=False, default=0)
        error_detail = Column(Text, nullable=True)
        latency_ms = Column(Float, nullable=True)

    class LiveArticleProcessing(Base):
        __tablename__ = "live_article_processing"
        article_id = Column(String(64), ForeignKey("live_news_items.id", ondelete="CASCADE"), primary_key=True)
        processing_status = Column(String(32), nullable=False, default="pending")
        attempts = Column(Integer, nullable=False, default=0)
        last_error = Column(Text, nullable=True)
        content_hash = Column(String(64), nullable=True)
        claims_json = Column(Text, nullable=False, default="[]")
        db_verification_verdict = Column(String(64), nullable=True)
        db_verification_json = Column(Text, nullable=True)
        dna_dependencies_json = Column(Text, nullable=True)
        community_matches_count = Column(Integer, nullable=False, default=0)
        processed_at = Column(String(64), nullable=True)
        updated_at = Column(String(64), nullable=False)

    class LiveEvent(Base):
        __tablename__ = "live_events"
        seq = Column(Integer, primary_key=True, autoincrement=True)
        id = Column(String(64), unique=True, nullable=False)
        event_type = Column(String(64), nullable=False)
        scope = Column(String(32), nullable=False, default="public")
        payload_json = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False)

    class CommunityReport(Base):
        __tablename__ = "community_reports"
        public_report_id = Column(String(64), primary_key=True)
        title = Column(Text, nullable=False)
        description = Column(Text, nullable=False)
        category = Column(String(64), nullable=False)
        language = Column(String(32), nullable=False, index=True)
        normalized_search_text = Column(Text, nullable=False)
        approximate_location = Column(String(255), nullable=False)
        event_occurred_at = Column(String(64), nullable=True)
        submitted_at = Column(String(64), nullable=False)
        status = Column(String(64), nullable=False, default="UNVERIFIED_COMMUNITY_REPORT")
        public_summary_redacted = Column(Text, nullable=False)
        is_public_summary_approved = Column(Integer, nullable=False, default=0)
        abuse_flags_json = Column(Text, nullable=False, default="[]")
        retention_expires_at = Column(String(64), nullable=False)
        is_deleted = Column(Integer, nullable=False, default=0)
        updated_at = Column(String(64), nullable=False)

    class CommunityReportPrivateMeta(Base):
        __tablename__ = "community_report_private_meta"
        report_id = Column(String(64), ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), primary_key=True)
        protected_exact_location = Column(Text, nullable=True)
        optional_contact = Column(Text, nullable=True)
        additional_observations = Column(Text, nullable=True)
        location_consent = Column(Integer, nullable=False, default=0)
        receipt_token_hash = Column(String(128), nullable=False)
        created_at = Column(String(64), nullable=False)

    class CommunityAttachment(Base):
        __tablename__ = "community_attachments"
        id = Column(String(64), primary_key=True)
        report_id = Column(String(64), ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), nullable=False, index=True)
        original_filename_safe = Column(String(255), nullable=False)
        media_type = Column(String(32), nullable=False)
        mime_type = Column(String(128), nullable=False)
        size_bytes = Column(Integer, nullable=False)
        sha256_hash = Column(String(64), nullable=False)
        restricted_storage_path = Column(Text, nullable=False)
        redacted_storage_path = Column(Text, nullable=True)
        exif_stripped = Column(Integer, nullable=False, default=0)
        scan_status = Column(String(64), nullable=False, default="validated_safe_format")
        created_at = Column(String(64), nullable=False)

    class CommunityReportReview(Base):
        __tablename__ = "community_report_reviews"
        id = Column(String(64), primary_key=True)
        report_id = Column(String(64), ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), nullable=False, index=True)
        reviewer_id = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        reviewer_name = Column(String(128), nullable=False)
        previous_status = Column(String(64), nullable=False)
        new_status = Column(String(64), nullable=False)
        abuse_flag = Column(String(64), nullable=True)
        notes = Column(Text, nullable=False)
        created_at = Column(String(64), nullable=False)

    class CommunityNewsMatch(Base):
        __tablename__ = "community_news_matches"
        id = Column(String(64), primary_key=True)
        report_id = Column(String(64), ForeignKey("community_reports.public_report_id", ondelete="CASCADE"), nullable=False, index=True)
        article_id = Column(String(64), ForeignKey("live_news_items.id", ondelete="CASCADE"), nullable=False, index=True)
        relationship_type = Column(String(64), nullable=False, default="COMMUNITY_REPORT_TO_NEWS_MATCH")
        matching_factors_json = Column(Text, nullable=False)
        matching_evidence_json = Column(Text, nullable=False)
        differences_json = Column(Text, nullable=False)
        reported_before_article_published = Column(Integer, nullable=True)
        temporal_summary = Column(Text, nullable=False)
        review_status = Column(String(64), nullable=False, default="pending_review")
        reviewed_by = Column(String(64), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
        review_notes = Column(Text, nullable=True)
        created_at = Column(String(64), nullable=False)
        updated_at = Column(String(64), nullable=False)

    SQLALCHEMY_AVAILABLE = True
except ImportError:
    Base = None
    SQLALCHEMY_AVAILABLE = False
