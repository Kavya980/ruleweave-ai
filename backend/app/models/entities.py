import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, utcnow


def new_uuid() -> str:
    return str(uuid.uuid4())


# 1. Users
class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="user", nullable=False)  # user | admin
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    organization: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    preferences: Mapped[Optional["UserPreference"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    interests: Mapped[List["UserInterest"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    notifications: Mapped[List["Notification"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    saved_policies: Mapped[List["SavedPolicy"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    feedback: Mapped[List["UserFeedback"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


# 2. UserPreferences
class UserPreference(Base, TimestampMixin):
    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    notification_frequency: Mapped[str] = mapped_column(
        String(32), default="immediate", nullable=False
    )  # immediate | daily_digest | weekly_digest
    email_notifications: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    in_app_notifications: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    relevance_threshold: Mapped[float] = mapped_column(Float, default=0.55, nullable=False)
    muted_topics: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    keywords: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)

    user: Mapped["User"] = relationship(back_populates="preferences")


# 3. UserInterests
class UserInterest(Base, TimestampMixin):
    __tablename__ = "user_interests"
    __table_args__ = (
        UniqueConstraint("user_id", "category", "subcategory", name="uq_user_interest_topic"),
        Index("ix_user_interests_user_category", "user_id", "category"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    subcategory: Mapped[str] = mapped_column(String(100), default="General", nullable=False)
    weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    user: Mapped["User"] = relationship(back_populates="interests")


# 4. PolicySources
class PolicySource(Base, TimestampMixin):
    __tablename__ = "policy_sources"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    issuing_authority: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1024), unique=True, nullable=False)
    connector_type: Mapped[str] = mapped_column(
        String(32), default="rss", nullable=False
    )  # rss | html | pdf | custom
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    check_interval_seconds: Mapped[int] = mapped_column(Integer, default=3600, nullable=False)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_success_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="healthy", nullable=False)
    documents_discovered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    failure_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    policies: Mapped[List["Policy"]] = relationship(back_populates="source")
    monitoring_runs: Mapped[List["MonitoringRun"]] = relationship(
        back_populates="source", cascade="all, delete-orphan"
    )


# 5. Policies
class Policy(Base, TimestampMixin):
    __tablename__ = "policies"
    __table_args__ = (Index("ix_policies_category_dept", "category", "department"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policy_sources.id", ondelete="RESTRICT"), nullable=False
    )
    policy_identifier: Mapped[Optional[str]] = mapped_column(String(120), unique=True, nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    category: Mapped[str] = mapped_column(String(100), index=True, nullable=False)
    department: Mapped[str] = mapped_column(String(255), nullable=False)
    issuing_authority: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    current_version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source: Mapped["PolicySource"] = relationship(back_populates="policies")
    versions: Mapped[List["PolicyVersion"]] = relationship(
        back_populates="policy",
        cascade="all, delete-orphan",
        order_by="PolicyVersion.version_number",
    )


# 6. PolicyVersions (Append-only immutable history)
class PolicyVersion(Base):
    __tablename__ = "policy_versions"
    __table_args__ = (
        UniqueConstraint("policy_id", "version_number", name="uq_policy_version_num"),
        Index("ix_policy_versions_hash", "content_hash"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    policy_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policies.id", ondelete="CASCADE"), nullable=False
    )
    previous_version_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("policy_versions.id", ondelete="SET NULL"), nullable=True
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    document_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    storage_path: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    document_format: Mapped[str] = mapped_column(String(32), default="pdf", nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    publication_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    effective_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(32), default="completed", nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    policy: Mapped["Policy"] = relationship(back_populates="versions")
    clauses: Mapped[List["PolicyClause"]] = relationship(
        back_populates="version", cascade="all, delete-orphan"
    )


# 7. PolicyClauses
class PolicyClause(Base):
    __tablename__ = "policy_clauses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policy_versions.id", ondelete="CASCADE"), index=True, nullable=False
    )
    section_heading: Mapped[str] = mapped_column(String(255), nullable=False)
    clause_number: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    clause_type: Mapped[str] = mapped_column(
        String(64), default="general", nullable=False
    )  # eligibility | financial_threshold | deadline | obligation | restriction | administrative
    clause_text: Mapped[str] = mapped_column(Text, nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    extracted_values: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    version: Mapped["PolicyVersion"] = relationship(back_populates="clauses")


# 8. PolicyChanges
class PolicyChange(Base, TimestampMixin):
    __tablename__ = "policy_changes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    policy_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policies.id", ondelete="CASCADE"), index=True, nullable=False
    )
    old_version_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("policy_versions.id", ondelete="SET NULL"), nullable=True
    )
    new_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policy_versions.id", ondelete="CASCADE"), nullable=False
    )
    change_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # added | removed | modified
    change_category: Mapped[str] = mapped_column(
        String(64), index=True, nullable=False
    )  # eligibility | financial_threshold | deadline | obligation | restriction | administrative | other
    significance: Mapped[str] = mapped_column(
        String(32), default="medium", nullable=False
    )  # low | medium | high | critical
    section_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    old_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    new_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    numerical_delta: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="pending", nullable=False
    )  # verified | partially_verified | requires_review | pending

    impacts: Mapped[List["ImpactAssessment"]] = relationship(
        back_populates="change", cascade="all, delete-orphan"
    )
    evidence: Mapped[List["EvidenceReference"]] = relationship(
        back_populates="change", cascade="all, delete-orphan"
    )


# 9. ImpactAssessments
class ImpactAssessment(Base, TimestampMixin):
    __tablename__ = "impact_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    change_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policy_changes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    previous_condition: Mapped[str] = mapped_column(Text, nullable=False)
    updated_condition: Mapped[str] = mapped_column(Text, nullable=False)
    difference_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    why_it_matters: Mapped[str] = mapped_column(Text, nullable=False)
    affected_groups: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    sample_profile_flags: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    uncertainties: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    recommended_steps: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    disclaimer: Mapped[str] = mapped_column(
        Text,
        default="Informational analysis only; not a legal or official eligibility determination.",
        nullable=False,
    )

    change: Mapped["PolicyChange"] = relationship(back_populates="impacts")


# 10. EvidenceReferences
class EvidenceReference(Base):
    __tablename__ = "evidence_references"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    change_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policy_changes.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policy_versions.id", ondelete="CASCADE"), nullable=False
    )
    source_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    section_reference: Mapped[str] = mapped_column(String(255), nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    claim_type: Mapped[str] = mapped_column(
        String(32), default="extracted_fact", nullable=False
    )  # extracted_fact | ai_interpretation | potential_implication | unverified
    confidence_score: Mapped[float] = mapped_column(Float, default=0.9, nullable=False)

    change: Mapped["PolicyChange"] = relationship(back_populates="evidence")


# 11. Notifications
class Notification(Base, TimestampMixin):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_read", "user_id", "is_read"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    policy_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policies.id", ondelete="CASCADE"), nullable=False
    )
    change_id: Mapped[Optional[str]] = mapped_column(
        String(36), ForeignKey("policy_changes.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.75, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(32), default="verified", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_saved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship(back_populates="notifications")


# 12. NotificationHistory
class NotificationHistory(Base):
    __tablename__ = "notification_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    notification_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("notifications.id", ondelete="CASCADE"), index=True, nullable=False
    )
    channel: Mapped[str] = mapped_column(String(32), nullable=False)  # in_app | email
    delivery_status: Mapped[str] = mapped_column(String(32), nullable=False)  # sent | failed | skipped
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sent_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# 13. UserFeedback
class UserFeedback(Base, TimestampMixin):
    __tablename__ = "user_feedback"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    policy_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policies.id", ondelete="CASCADE"), nullable=False
    )
    action: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # opened | saved | dismissed | marked_important
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="feedback")


# 14. MonitoringRuns
class MonitoringRun(Base):
    __tablename__ = "monitoring_runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policy_sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # running | completed | failed
    documents_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    new_versions_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_ms: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    source: Mapped["PolicySource"] = relationship(back_populates="monitoring_runs")


# 15. AgentExecutionLogs
class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    workflow_run_id: Mapped[str] = mapped_column(String(36), index=True, nullable=False)
    agent_name: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)  # started | completed | failed | skipped
    duration_ms: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    details: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# 16. SavedPolicies
class SavedPolicy(Base, TimestampMixin):
    __tablename__ = "saved_policies"
    __table_args__ = (UniqueConstraint("user_id", "policy_id", name="uq_user_saved_policy"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    policy_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("policies.id", ondelete="CASCADE"), nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="saved_policies")


# 17. Reports
class Report(Base, TimestampMixin):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    report_type: Mapped[str] = mapped_column(String(64), default="policy_digest", nullable=False)
    parameters: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
