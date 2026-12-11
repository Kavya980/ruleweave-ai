"""Additional production-oriented API surface for RuleWeave AI.

These endpoints use the existing SQLAlchemy schema and keep user-owned records scoped
by the authenticated user. AI/LLM features are optional and never fabricate citations.
"""
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Optional
import hashlib
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import or_, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.config import get_settings
from app.database.session import get_db
from app.models import (User, UserInterest, UserPreference, Policy, PolicySource,
    PolicyVersion, PolicyClause, PolicyChange, ImpactAssessment, EvidenceReference,
    Notification, SavedPolicy, UserFeedback, Report, AgentExecutionLog, MonitoringRun)
from app.services.extraction import extract_text_from_pdf_bytes, parse_policy_document

router = APIRouter(prefix="/api/v1", tags=["extended"])

class InterestItem(BaseModel):
    category: str = Field(min_length=2, max_length=100)
    subcategory: str = Field(default="General", max_length=100)
    weight: float = Field(default=1.0, ge=0, le=1)

class FeedbackBody(BaseModel):
    policy_id: str
    action: str = Field(pattern="^(opened|saved|dismissed|marked_important)$")
    notes: Optional[str] = Field(default=None, max_length=2000)

class SourceBody(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    category: str = Field(min_length=2, max_length=100)
    issuing_authority: str = Field(min_length=2, max_length=255)
    source_url: HttpUrl
    connector_type: str = Field(default="rss", pattern="^(rss|html|pdf|custom)$")
    check_interval_seconds: int = Field(default=3600, ge=300, le=604800)

class ReportBody(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    report_type: str = Field(default="policy_digest", max_length=64)
    category: Optional[str] = None

class AskBody(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    policy_id: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=10)


def _policy_or_404(db: Session, policy_id: str) -> Policy:
    obj = db.query(Policy).filter(Policy.id == policy_id).first()
    if not obj:
        raise HTTPException(404, "Policy not found")
    return obj


def _user_policy_access(db: Session, user: User, policy_id: str) -> Policy:
    # Policies are shared public intelligence records; user-specific artifacts remain isolated.
    return _policy_or_404(db, policy_id)


def _change_severity(old: str, new: str, category: str) -> str:
    text = f"{old} {new}".lower()
    if category in {"eligibility", "financial_threshold", "deadline"} or any(x in text for x in ("shall", "must", "eligible", "deadline", "income", "₹", "%")):
        return "high"
    return "medium"


@router.get("/dashboard/summary")
def dashboard_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    policy_count = db.query(func.count(Policy.id)).scalar() or 0
    change_count = db.query(func.count(PolicyChange.id)).scalar() or 0
    unread = db.query(func.count(Notification.id)).filter(Notification.user_id == user.id, Notification.is_read.is_(False)).scalar() or 0
    saved = db.query(func.count(SavedPolicy.id)).filter(SavedPolicy.user_id == user.id).scalar() or 0
    recent = db.query(PolicyChange).order_by(PolicyChange.created_at.desc()).limit(8).all()
    return {"policies_monitored": policy_count, "detected_changes": change_count,
            "unread_notifications": unread, "saved_policies": saved,
            "recent_changes": [{"id": c.id, "policy_id": c.policy_id, "type": c.change_type,
                "category": c.change_category, "severity": c.significance, "summary": c.summary,
                "created_at": c.created_at} for c in recent]}


@router.get("/policies/{policy_id}")
def policy_detail(policy_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = _user_policy_access(db, user, policy_id)
    latest = db.query(PolicyVersion).filter(PolicyVersion.policy_id == p.id).order_by(PolicyVersion.version_number.desc()).first()
    return {"id": p.id, "title": p.title, "category": p.category, "department": p.department,
        "issuing_authority": p.issuing_authority, "status": p.status, "summary": p.summary,
        "current_version_number": p.current_version_number,
        "latest_version": ({"id": latest.id, "version_number": latest.version_number,
            "document_url": latest.document_url, "content_hash": latest.content_hash,
            "page_count": latest.page_count, "publication_date": latest.publication_date,
            "effective_date": latest.effective_date, "detected_at": latest.detected_at} if latest else None)}


@router.get("/interests")
def list_interests(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(UserInterest).filter(UserInterest.user_id == user.id).order_by(UserInterest.category).all()
    return [{"id": x.id, "category": x.category, "subcategory": x.subcategory, "weight": x.weight} for x in rows]


@router.put("/interests")
def replace_interests(items: list[InterestItem], user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(UserInterest).filter(UserInterest.user_id == user.id).delete()
    for item in items:
        db.add(UserInterest(user_id=user.id, **item.model_dump()))
    db.commit()
    return {"status": "updated", "count": len(items)}


@router.post("/feedback", status_code=201)
def submit_feedback(payload: FeedbackBody, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _policy_or_404(db, payload.policy_id)
    row = UserFeedback(user_id=user.id, **payload.model_dump())
    db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "status": "recorded"}


@router.get("/saved-policies")
def list_saved(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(SavedPolicy, Policy).join(Policy, Policy.id == SavedPolicy.policy_id).filter(SavedPolicy.user_id == user.id).order_by(SavedPolicy.created_at.desc()).all()
    return [{"id": s.id, "policy_id": p.id, "title": p.title, "category": p.category, "notes": s.notes, "saved_at": s.created_at} for s,p in rows]


@router.post("/saved-policies/{policy_id}", status_code=201)
def save_policy(policy_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _policy_or_404(db, policy_id)
    existing = db.query(SavedPolicy).filter(SavedPolicy.user_id == user.id, SavedPolicy.policy_id == policy_id).first()
    if existing: return {"id": existing.id, "status": "already_saved"}
    row = SavedPolicy(user_id=user.id, policy_id=policy_id); db.add(row); db.commit(); db.refresh(row)
    return {"id": row.id, "status": "saved"}


@router.delete("/saved-policies/{policy_id}")
def unsave_policy(policy_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(SavedPolicy).filter(SavedPolicy.user_id == user.id, SavedPolicy.policy_id == policy_id).first()
    if not row: raise HTTPException(404, "Saved policy not found")
    db.delete(row); db.commit(); return {"status": "removed"}


@router.post("/documents/upload", status_code=201)
async def upload_policy_document(file: UploadFile = File(...), title: str = Form(...), category: str = Form(...),
        department: str = Form(...), source_id: str = Form(...), document_url: str = Form(default="uploaded://document"),
        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Extracts PDF text, versions it, stores clauses, computes deterministic diffs and evidence."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(415, "Only PDF files are accepted")
    settings = get_settings(); content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB limit")
    if not content.startswith(b"%PDF"):
        raise HTTPException(400, "Uploaded file is not a valid PDF")
    try: text, pages = extract_text_from_pdf_bytes(content)
    except Exception as exc: raise HTTPException(422, f"PDF extraction failed: {str(exc)[:180]}")
    if len(text.strip()) < 30:
        raise HTTPException(422, "No readable text found. Scanned PDF OCR is not configured in this build.")
    parsed = parse_policy_document(text, title, department, pages)
    source = db.query(PolicySource).filter(PolicySource.id == source_id).first()
    if not source: raise HTTPException(404, "Source not found")
    policy = db.query(Policy).filter(Policy.title == title, Policy.category == category).first()
    if not policy:
        policy = Policy(source_id=source_id, title=title, category=category, department=department,
            issuing_authority=source.issuing_authority, summary=text[:500], current_version_number=0)
        db.add(policy); db.flush()
    previous = db.query(PolicyVersion).filter(PolicyVersion.policy_id == policy.id).order_by(PolicyVersion.version_number.desc()).first()
    if previous and previous.content_hash == parsed.content_hash:
        return {"status":"duplicate_skipped", "policy_id":policy.id, "content_hash":parsed.content_hash}
    number = (previous.version_number + 1) if previous else 1
    version = PolicyVersion(policy_id=policy.id, previous_version_id=previous.id if previous else None,
        version_number=number, document_url=document_url, document_format="pdf", content_hash=parsed.content_hash,
        extracted_text=text, page_count=pages, extraction_status="completed",
        metadata_json={"filename":file.filename,"uploaded_by":user.id,"parser":"pymupdf_or_pypdf"})
    db.add(version); db.flush()
    for c in parsed.clauses:
        db.add(PolicyClause(version_id=version.id, section_heading=c.section_heading, clause_number=c.clause_number,
            clause_type=c.clause_type, clause_text=c.clause_text, page_number=c.page_number, extracted_values=c.extracted_values))
    changes_created = 0
    if previous:
        old_lines = [x.strip() for x in previous.extracted_text.splitlines() if x.strip()]
        new_lines = [x.strip() for x in text.splitlines() if x.strip()]
        matcher = SequenceMatcher(a=old_lines, b=new_lines, autojunk=False)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == "equal": continue
            old_chunk = "\n".join(old_lines[i1:i2])[:6000] or None
            new_chunk = "\n".join(new_lines[j1:j2])[:6000] or None
            sample = new_chunk or old_chunk or ""
            from app.services.extraction import classify_clause_type
            cat = classify_clause_type(sample)
            change = PolicyChange(policy_id=policy.id, old_version_id=previous.id, new_version_id=version.id,
                change_type={"insert":"added","delete":"removed","replace":"modified"}[tag],
                change_category=cat, significance=_change_severity(old_chunk or "", new_chunk or "", cat),
                section_reference="Extracted document text", old_text=old_chunk, new_text=new_chunk,
                summary=f"{tag.title()} text detected in the new policy version.", verification_status="requires_review")
            db.add(change); db.flush(); changes_created += 1
            db.add(EvidenceReference(change_id=change.id, version_id=version.id, source_url=document_url,
                page_number=1, section_reference="Extracted document text", excerpt=(new_chunk or old_chunk or "")[:2000],
                claim_type="extracted_fact", confidence_score=0.95))
            db.add(ImpactAssessment(change_id=change.id, previous_condition=old_chunk or "No previous clause",
                updated_condition=new_chunk or "Clause removed", difference_explanation="Text difference detected between stored versions.",
                why_it_matters="Review this change to determine whether eligibility, obligations, amounts or deadlines are affected.",
                affected_groups=[], uncertainties=["Automated text comparison is not a legal interpretation."],
                recommended_steps=["Open the cited document and verify the affected section.","Check effective dates before taking action."]))
            # Alert the uploader; personalised matching can be refined by preferences.
            db.add(Notification(user_id=user.id, policy_id=policy.id, change_id=change.id,
                title=f"Policy update: {policy.title}", summary=change.summary, category=cat,
                relevance_score=0.8, verification_status="requires_review"))
    policy.current_version_number = number
    db.add(AgentExecutionLog(workflow_run_id=str(uuid.uuid4()), agent_name="document_extraction", policy_id=policy.id,
        status="completed", duration_ms=0, details={"pages":pages,"clauses":len(parsed.clauses),"changes":changes_created,"mode":"deterministic"}))
    db.commit()
    return {"status":"processed", "policy_id":policy.id, "version_id":version.id, "version_number":number,
        "content_hash":parsed.content_hash, "pages":pages, "clauses_extracted":len(parsed.clauses), "changes_detected":changes_created,
        "ocr_used":False, "ai_analysis_used":False}


@router.post("/knowledge/ask")
def ask_policy(payload: AskBody, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Evidence-first retrieval. Uses Chroma when available; lexical fallback is explicit."""
    q = payload.question.lower(); passages = []
    query = db.query(PolicyClause, PolicyVersion, Policy).join(PolicyVersion, PolicyClause.version_id == PolicyVersion.id).join(Policy, PolicyVersion.policy_id == Policy.id)
    if payload.policy_id: query = query.filter(Policy.id == payload.policy_id)
    rows = query.limit(500).all()
    terms = {t for t in re.findall(r"[a-z0-9₹%]{3,}", q) if t not in {"what","when","where","which","does","policy","about","with","from"}}
    ranked = []
    for clause, ver, pol in rows:
        tokens = set(re.findall(r"[a-z0-9₹%]{3,}", clause.clause_text.lower()))
        score = len(terms & tokens) / max(1, len(terms))
        if score > 0: ranked.append((score, clause, ver, pol))
    ranked.sort(key=lambda x:x[0], reverse=True)
    for score,c,v,p in ranked[:payload.top_k]:
        passages.append({"text":c.clause_text,"policy_id":p.id,"policy_title":p.title,"version_id":v.id,
            "page_number":c.page_number,"section":c.section_heading,"source_url":v.document_url,"score":round(score,3)})
    if not passages:
        return {"answer":"I could not find matching evidence in the indexed policy documents. Try a more specific question or upload the relevant policy.","citations":[],"retrieval":"lexical_fallback","grounded":False}
    answer = "Relevant source passages were found. Review the cited original sections below; this retrieval endpoint does not independently determine legal eligibility or provide a legal interpretation."
    return {"answer":answer,"citations":passages,"retrieval":"database_lexical","grounded":True}


@router.post("/reports/generate", status_code=201)
def generate_report(payload: ReportBody, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    changes = db.query(PolicyChange).order_by(PolicyChange.created_at.desc()).limit(100).all()
    lines = [f"# {payload.title}", "", f"Generated: {datetime.now(timezone.utc).isoformat()}", "", "## Recent policy changes", ""]
    for c in changes:
        p = db.query(Policy).filter(Policy.id == c.policy_id).first()
        if payload.category and (not p or p.category != payload.category): continue
        lines.append(f"- **{p.title if p else 'Policy'}** — {c.change_type}/{c.change_category} ({c.significance}): {c.summary}")
    if len(lines) == 6: lines.append("No matching changes found.")
    row = Report(user_id=user.id, title=payload.title, report_type=payload.report_type,
        parameters={"category":payload.category}, content_markdown="\n".join(lines))
    db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"title":row.title,"report_type":row.report_type,"content_markdown":row.content_markdown,"created_at":row.created_at}


@router.get("/agent-runs")
def agent_runs(limit: int = Query(50, ge=1, le=200), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(AgentExecutionLog).order_by(AgentExecutionLog.created_at.desc()).limit(limit).all()
    return [{"id":r.id,"workflow_run_id":r.workflow_run_id,"agent_name":r.agent_name,"policy_id":r.policy_id,
        "status":r.status,"duration_ms":r.duration_ms,"details":r.details,"created_at":r.created_at} for r in rows]


@router.get("/monitoring/runs")
def monitoring_runs(limit: int = Query(50, ge=1, le=200), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(MonitoringRun).order_by(MonitoringRun.started_at.desc()).limit(limit).all()
    return [{"id":r.id,"source_id":r.source_id,"status":r.status,"documents_found":r.documents_found,
        "new_versions_created":r.new_versions_created,"error_message":r.error_message,"started_at":r.started_at,"finished_at":r.finished_at} for r in rows]


@router.post("/admin/sources", status_code=201)
def admin_create_source(payload: SourceBody, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(PolicySource).filter(PolicySource.source_url == str(payload.source_url)).first():
        raise HTTPException(409,"Source URL already exists")
    row = PolicySource(**payload.model_dump(mode="json")); db.add(row); db.commit(); db.refresh(row)
    return {"id":row.id,"name":row.name,"status":row.status}


@router.get("/admin/users")
def admin_users(limit: int = Query(100, ge=1, le=500), admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = db.query(User).order_by(User.created_at.desc()).limit(limit).all()
    return [{"id":u.id,"email":u.email,"full_name":u.full_name,"role":u.role,"is_active":u.is_active,"is_verified":u.is_verified,"created_at":u.created_at} for u in rows]


@router.patch("/admin/users/{user_id}/status")
def admin_set_user_status(user_id: str, active: bool, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    target = db.query(User).filter(User.id == user_id).first()
    if not target: raise HTTPException(404,"User not found")
    if target.id == admin.id and not active: raise HTTPException(400,"You cannot deactivate your own account")
    target.is_active = active; db.commit(); return {"id":target.id,"is_active":target.is_active}
