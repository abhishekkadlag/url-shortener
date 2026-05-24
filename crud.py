import random
import string
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import Request

import models
import schemas


def generate_code(length: int = 6) -> str:
    chars = string.ascii_letters + string.digits
    return "".join(random.choices(chars, k=length))


def generate_unique_code(db: Session, length: int = 6) -> str:
    for _ in range(10):
        code = generate_code(length)
        if not get_url_by_code(db, code):
            return code
    # Fallback to longer code
    return generate_code(length + 2)


def get_url_by_code(db: Session, short_code: str):
    return db.query(models.URL).filter(models.URL.short_code == short_code).first()


def create_url(db: Session, payload: schemas.URLCreate, code: str):
    url = models.URL(
        original_url=str(payload.original_url),
        short_code=code,
        expires_at=payload.expires_at,
    )
    db.add(url)
    db.commit()
    db.refresh(url)
    return url


def record_click(db: Session, url: models.URL, request: Request):
    url.clicks += 1
    referrer = request.headers.get("referer") or request.headers.get("referrer")
    log = models.ClickLog(
        url_id=url.id,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        referrer=referrer,
    )
    db.add(log)
    db.commit()


def get_all_urls(db: Session, skip: int = 0, limit: int = 50):
    return db.query(models.URL).order_by(models.URL.created_at.desc()).offset(skip).limit(limit).all()


def toggle_url(db: Session, short_code: str, active: bool):
    url = get_url_by_code(db, short_code)
    if not url:
        return None
    url.is_active = active
    db.commit()
    db.refresh(url)
    return url


def delete_url(db: Session, short_code: str):
    url = get_url_by_code(db, short_code)
    if not url:
        return False
    db.delete(url)
    db.commit()
    return True


def get_click_details(db: Session, url_id: int):
    return (
        db.query(models.ClickLog)
        .filter(models.ClickLog.url_id == url_id)
        .order_by(models.ClickLog.clicked_at.desc())
        .all()
    )


def clicks_by_day(db: Session, url_id: int):
    rows = (
        db.query(
            func.date(models.ClickLog.clicked_at).label("day"),
            func.count(models.ClickLog.id).label("count"),
        )
        .filter(models.ClickLog.url_id == url_id)
        .group_by(func.date(models.ClickLog.clicked_at))
        .order_by(func.date(models.ClickLog.clicked_at))
        .all()
    )
    return [{"day": str(r.day), "clicks": r.count} for r in rows]


def top_referrers(db: Session, url_id: int):
    rows = (
        db.query(models.ClickLog.referrer, func.count(models.ClickLog.id).label("count"))
        .filter(models.ClickLog.url_id == url_id, models.ClickLog.referrer != None)
        .group_by(models.ClickLog.referrer)
        .order_by(func.count(models.ClickLog.id).desc())
        .limit(5)
        .all()
    )
    return [{"referrer": r.referrer, "count": r.count} for r in rows]


def global_stats(db: Session):
    total_urls = db.query(func.count(models.URL.id)).scalar()
    total_clicks = db.query(func.sum(models.URL.clicks)).scalar() or 0
    active_urls = db.query(func.count(models.URL.id)).filter(models.URL.is_active == True).scalar()
    top_urls = (
        db.query(models.URL)
        .order_by(models.URL.clicks.desc())
        .limit(5)
        .all()
    )
    return {
        "total_urls": total_urls,
        "active_urls": active_urls,
        "total_clicks": int(total_clicks),
        "top_urls": [
            {"short_code": u.short_code, "original_url": u.original_url, "clicks": u.clicks}
            for u in top_urls
        ],
    }
