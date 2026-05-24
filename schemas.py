from pydantic import BaseModel, HttpUrl, Field
from typing import Optional
from datetime import datetime


class URLCreate(BaseModel):
    original_url: HttpUrl
    custom_alias: Optional[str] = Field(None, min_length=3, max_length=20, pattern=r"^[a-zA-Z0-9_-]+$")
    expires_at: Optional[datetime] = None


class URLResponse(BaseModel):
    id: int
    original_url: str
    short_code: str
    short_url: str
    clicks: int
    is_active: bool
    expires_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


class ClickDetail(BaseModel):
    id: int
    ip_address: Optional[str]
    user_agent: Optional[str]
    referrer: Optional[str]
    clicked_at: datetime

    class Config:
        from_attributes = True


class URLAnalytics(BaseModel):
    short_code: str
    original_url: str
    total_clicks: int
    clicks_by_day: list[dict]
    top_referrers: list[dict]
    recent_clicks: list[ClickDetail]
