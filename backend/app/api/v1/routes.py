from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.agents.workflow import run_policy_pipeline
from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password
from app.database.session import get_db
from app.models import (
    AgentExecutionLog,
    EvidenceReference,
    ImpactAssessment,
    MonitoringRun,
    Notification,
    Policy,
    PolicyChange,
    PolicyClause,
    PolicySource,
    PolicyVersion,
    Report,
    SavedPolicy,
    User,
    UserFeedback,
    UserInterest,
    UserPreference,
)
from app.schemas.dto import (
    FeedbackCreate,
    LoginRequest,
    ManualIngestRequest,
    PreferenceUpdate,
    RegisterRequest,
    ReportCreate,
    SourceCreate,
    TokenResponse,
    UserResponse,
)

api_router = APIRouter(prefix="/api/v1")


# 1. /api/v1/auth
@api_router.post("/auth/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["auth"])
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email.lower()).first():
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        email=payload.email.lower(),
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        organization=payload.organization,
    )
    db.add(user)
    db.flush()
    db.add(UserPreference(user_id=user.id))
    db.commit()
    db.refresh(user)
    return user


@api_router.post("/auth/login", response_model=TokenResponse, tags=["auth"])
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower()).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenResponse(
        access_token=create_access_token(user.id, role=user.role),
        refresh_token=create_refresh_token(user.id),
    )


# 2. /api/v1/users
@api_router.get("/users/me", response_model=UserResponse, tags=["users"])
def get_me(user: User = Depends(get_current_user)):
    return user


# 3. /api/v1/preferences
@api_router.get("/preferences", tags=["preferences"])
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    interests = [i.category for i in db.query(UserInterest).filter(UserInterest.user_id == user.id).all()]
    return {
        "notification_frequency": pref.notification_frequency if pref else "immediate",
        "email_notifications": pref.email_notifications if pref else False,
        "in_app_notifications": pref.in_app_notifications if pref else True,
        "relevance_threshold": pref.relevance_threshold if pref else 0.55,
        "muted_topics": pref.muted_topics if pref else [],
        "keywords": pref.keywords if pref else [],
        "interests": interests,
    }


@api_router.put("/preferences", tags=["preferences"])
def update_preferences(payload: PreferenceUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not pref:
        pref = UserPreference(user_id=user.id)
        db.add(pref)
    for field in ("notification_frequency", "email_notifications", "in_app_notifications", "relevance_threshold", "muted_topics", "keywords"):
        val = getattr(payload, field)
        if val is not None:
            setattr(pref, field, val)
    if payload.interests is not None:
        db.query(UserInterest).filter(UserInterest.user_id == user.id).delete()
        for cat in dict.fromkeys(payload.interests):
            db.add(UserInterest(user_id=user.id, category=cat))
    db.commit()
    return {"status": "updated"}


# 4. /api/v1/sources
@api_router.get("/sources", tags=["sources"])
def list_sources(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    sources = db.query(PolicySource).order_by(PolicySource.name).all()
    return [{"id": s.id, "name": s.name, "category": s.category, "issuing_authority": s.issuing_authority,
             "source_url": s.source_url, "connector_type": s.connector_type, "status": s.status,
             "documents_discovered": s.documents_discovered, "failure_count": s.failure_count,
             "last_checked_at": s.last_checked_at, "last_success_at": s.last_success_at} for s in sources]


@api_router.post("/sources", status_code=201, tags=["sources"])
def create_source(payload: SourceCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)):
    src = PolicySource(**payload.model_dump())
    db.add(src)
    db.commit()
    db.refresh(src)
    return {"id": src.id, "name": src.name}


# 5. /api/v1/monitoring
@api_router.post("/monitoring/ingest", tags=["monitoring"])
def ingest_policy_document(
    payload: ManualIngestRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Triggers the full 7-agent ingestion, versioning, comparison, impact, verification & notification workflow."""
    existing_policy = db.query(Policy).filter(Policy.title == payload.policy_title).first()
    prev_version = existing_policy.versions[-1] if existing_policy and existing_policy.versions else None

    users_data = []
    for u in db.query(User).filter(User.is_active.is_(True)).all():
        u_interests = [i.category for i in u.interests]
        pref = u.preferences
        users_data.append({
            "user_id": u.id,
            "interests": u_interests,
            "keywords": pref.keywords if pref else [],
            "muted_topics": pref.muted_topics if pref else [],
            "relevance_threshold": pref.relevance_threshold if pref else 0.55,
        })

    result = run_policy_pipeline(
        source_url=payload.document_url,
        policy_title=payload.policy_title,
        policy_category=payload.category,
        department=payload.department,
        raw_text=payload.raw_text,
        previous_raw_text=prev_version.extracted_text if prev_version else None,
        users=users_data,
    )

    if result.get("is_duplicate"):
        return {"status": "duplicate_skipped", "workflow_run_id": result["workflow_run_id"]}

    if not existing_policy:
        existing_policy = Policy(
            source_id=payload.source_id,
            title=payload.policy_title,
            category=payload.category,
            department=payload.department,
            issuing_authority=payload.department,
            current_version_number=1,
            summary=payload.raw_text[:300],
        )
        db.add(existing_policy)
        db.flush()
    else:
        existing_policy.current_version_number += 1

    new_ver = PolicyVersion(
        policy_id=existing_policy.id,
        previous_version_id=prev_version.id if prev_version else None,
        version_number=existing_policy.current_version_number,
        document_url=payload.document_url,
        content_hash=result["extracted_doc"]["content_hash"],
        extracted_text=payload.raw_text,
    )
    db.add(new_ver)
    db.flush()

    for c in result["extracted_doc"]["clauses"]:
        db.add(PolicyClause(
            version_id=new_ver.id,
            section_heading=c["section_heading"],
            clause_number=c["clause_number"],
            clause_type=c["clause_type"],
            clause_text=c["clause_text"],
            page_number=c["page_number"],
            extracted_values=c["extracted_values"],
        ))

    first_change_id = None
    for idx, ch in enumerate(result.get("detected_changes", [])):
        pc = PolicyChange(
            policy_id=existing_policy.id,
            old_version_id=prev_version.id if prev_version else None,
            new_version_id=new_ver.id,
            change_type=ch["change_type"],
            change_category=ch["change_category"],
            significance=ch["significance"],
            section_reference=ch["section_reference"],
            old_text=ch["old_text"],
            new_text=ch["new_text"],
            summary=ch["summary"],
            numerical_delta=ch["numerical_delta"],
            verification_status=result.get("verification_status", "verified"),
        )
        db.add(pc)
        db.flush()
        if first_change_id is None:
            first_change_id = pc.id
        if idx < len(result.get("impact_assessments", [])):
            imp = result["impact_assessments"][idx]
            db.add(ImpactAssessment(
                change_id=pc.id,
                previous_condition=imp["previous_condition"],
                updated_condition=imp["updated_condition"],
                difference_explanation=imp["difference_explanation"],
                why_it_matters=imp["why_it_matters"],
                affected_groups=imp["affected_groups"],
                sample_profile_flags=imp["sample_profile_flags"],
                uncertainties=imp["uncertainties"],
                recommended_steps=imp["recommended_steps"],
            ))
        db.add(EvidenceReference(
            change_id=pc.id,
            version_id=new_ver.id,
            source_url=payload.document_url,
            page_number=ch["page_number"],
            section_reference=ch["section_reference"],
            excerpt=(ch["new_text"] or ch["old_text"] or "")[:500],
            claim_type="extracted_fact",
        ))

    for match in result.get("matched_users", []):
        db.add(Notification(
            user_id=match["user_id"],
            policy_id=existing_policy.id,
            change_id=first_change_id,
            title=f"Policy Update: {existing_policy.title}",
            summary=f"{len(result.get('detected_changes', []))} change(s) detected in {existing_policy.category}.",
            category=existing_policy.category,
            relevance_score=match["relevance_score"],
            verification_status=result.get("verification_status", "verified"),
        ))

    for log in result.get("execution_logs", []):
        db.add(AgentExecutionLog(
            workflow_run_id=log["workflow_run_id"],
            agent_name=log["agent_name"],
            policy_id=existing_policy.id,
            status=log["status"],
            duration_ms=log["duration_ms"],
            details=log["details"],
        ))

    db.commit()
    return {
        "status": "processed",
        "policy_id": existing_policy.id,
        "version_number": new_ver.version_number,
        "changes_detected": len(result.get("detected_changes", [])),
        "verification_status": result.get("verification_status"),
        "notifications_created": result.get("notifications_created", 0),
        "llm_status": result.get("llm_status"),
    }


# 6. /api/v1/policies
@api_router.get("/policies", tags=["policies"])
def list_policies(
    category: Optional[str] = None,
    q: Optional[str] = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    query = db.query(Policy)
    if category:
        query = query.filter(Policy.category == category)
    if q:
        query = query.filter(Policy.title.ilike(f"%{q}%"))
    total = query.count()
    items = query.order_by(Policy.updated_at.desc()).offset(offset).limit(limit).all()
    return {
        "total": total,
        "items": [
            {
                "id": p.id,
                "title": p.title,
                "category": p.category,
                "department": p.department,
                "issuing_authority": p.issuing_authority,
                "current_version_number": p.current_version_number,
                "summary": p.summary,
                "updated_at": p.updated_at,
            }
            for p in items
        ],
    }


# 7. /api/v1/versions
@api_router.get("/versions/{policy_id}", tags=["versions"])
def list_versions(policy_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    versions = db.query(PolicyVersion).filter(PolicyVersion.policy_id == policy_id).order_by(PolicyVersion.version_number.desc()).all()
    return [
        {
            "id": v.id,
            "version_number": v.version_number,
            "document_url": v.document_url,
            "content_hash": v.content_hash,
            "detected_at": v.detected_at,
            "page_count": v.page_count,
        }
        for v in versions
    ]


# 8. /api/v1/changes
@api_router.get("/changes", tags=["changes"])
def list_changes(policy_id: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    q = db.query(PolicyChange)
    if policy_id:
        q = q.filter(PolicyChange.policy_id == policy_id)
    changes = q.order_by(PolicyChange.created_at.desc()).limit(50).all()
    return [
        {
            "id": c.id,
            "policy_id": c.policy_id,
            "change_type": c.change_type,
            "change_category": c.change_category,
            "significance": c.significance,
            "section_reference": c.section_reference,
            "old_text": c.old_text,
            "new_text": c.new_text,
            "summary": c.summary,
            "numerical_delta": c.numerical_delta,
            "verification_status": c.verification_status,
            "created_at": c.created_at,
        }
        for c in changes
    ]


# 9. /api/v1/impact
@api_router.get("/impact", tags=["impact"])
def list_impacts(change_id: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    q = db.query(ImpactAssessment)
    if change_id:
        q = q.filter(ImpactAssessment.change_id == change_id)
    return [
        {
            "id": i.id,
            "change_id": i.change_id,
            "previous_condition": i.previous_condition,
            "updated_condition": i.updated_condition,
            "difference_explanation": i.difference_explanation,
            "why_it_matters": i.why_it_matters,
            "affected_groups": i.affected_groups,
            "sample_profile_flags": i.sample_profile_flags,
            "uncertainties": i.uncertainties,
            "recommended_steps": i.recommended_steps,
            "disclaimer": i.disclaimer,
        }
        for i in q.order_by(ImpactAssessment.created_at.desc()).limit(50).all()
    ]


# 10. /api/v1/verification
@api_router.get("/verification/{change_id}", tags=["verification"])
def get_verification_evidence(change_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    refs = db.query(EvidenceReference).filter(EvidenceReference.change_id == change_id).all()
    return [
        {
            "id": r.id,
            "source_url": r.source_url,
            "page_number": r.page_number,
            "section_reference": r.section_reference,
            "excerpt": r.excerpt,
            "claim_type": r.claim_type,
            "confidence_score": r.confidence_score,
        }
        for r in refs
    ]


# 11. /api/v1/notifications
@api_router.get("/notifications", tags=["notifications"])
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(Notification).filter(Notification.user_id == user.id).order_by(Notification.created_at.desc()).all()
    return [
        {
            "id": n.id,
            "policy_id": n.policy_id,
            "change_id": n.change_id,
            "title": n.title,
            "summary": n.summary,
            "category": n.category,
            "relevance_score": n.relevance_score,
            "verification_status": n.verification_status,
            "is_read": n.is_read,
            "is_saved": n.is_saved,
            "created_at": n.created_at,
        }
        for n in items
    ]


@api_router.patch("/notifications/{notification_id}/read", tags=["notifications"])
def mark_notification_read(notification_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notification_id, Notification.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return {"status": "read"}


# 12. /api/v1/reports
@api_router.get("/reports", tags=["reports"])
def list_reports(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return [{"id": r.id, "title": r.title, "report_type": r.report_type, "created_at": r.created_at}
            for r in db.query(Report).filter(Report.user_id == user.id).order_by(Report.created_at.desc()).all()]


@api_router.post("/reports", status_code=201, tags=["reports"])
def create_report(payload: ReportCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = db.query(PolicyChange).count()
    md = f"# {payload.title}\n\nGenerated for {user.full_name}. Total tracked policy changes: {count}."
    rep = Report(user_id=user.id, title=payload.title, report_type=payload.report_type, content_markdown=md)
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return {"id": rep.id, "title": rep.title, "content_markdown": rep.content_markdown}


# 13. /api/v1/admin & Dashboard Overview
@api_router.get("/admin/overview", tags=["admin"])
def dashboard_overview(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    settings = get_settings()
    return {
        "monitored_policies": db.query(func.count(Policy.id)).scalar() or 0,
        "significant_changes": db.query(func.count(PolicyChange.id)).filter(PolicyChange.significance.in_(["high", "critical"])).scalar() or 0,
        "verified_updates": db.query(func.count(PolicyChange.id)).filter(PolicyChange.verification_status == "verified").scalar() or 0,
        "unread_notifications": db.query(func.count(Notification.id)).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).scalar() or 0,
        "active_sources": db.query(func.count(PolicySource.id)).filter(PolicySource.is_active.is_(True)).scalar() or 0,
        "llm_configured": settings.llm_configured,
        "email_configured": settings.email_configured,
    }
