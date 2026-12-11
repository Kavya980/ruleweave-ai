from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=128)
    organization: Optional[str] = None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    organization: Optional[str] = None
    is_verified: bool

    class Config:
        from_attributes = True


class PreferenceUpdate(BaseModel):
    notification_frequency: Optional[str] = None
    email_notifications: Optional[bool] = None
    in_app_notifications: Optional[bool] = None
    relevance_threshold: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    muted_topics: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    interests: Optional[List[str]] = None


class SourceCreate(BaseModel):
    name: str
    category: str
    issuing_authority: str
    source_url: str
    connector_type: str = "rss"
    check_interval_seconds: int = 3600


class ManualIngestRequest(BaseModel):
    source_id: str
    policy_title: str
    category: str
    department: str
    document_url: str
    raw_text: str


class FeedbackCreate(BaseModel):
    policy_id: str
    action: str  # opened | saved | dismissed | marked_important
    notes: Optional[str] = None


class ReportCreate(BaseModel):
    title: str
    report_type: str = "policy_digest"
    category: Optional[str] = None
