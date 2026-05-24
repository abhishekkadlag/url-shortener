from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
import uvicorn

from database import get_db, engine
import models
import schemas
import crud

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="URL Shortener",
    description="A scalable URL shortening service with analytics, custom aliases, and expiry support.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_URL = "http://localhost:8002"


# ─── URL Management ──────────────────────────────────────────────────────────

@app.post("/shorten", response_model=schemas.URLResponse, tags=["URLs"])
def shorten_url(payload: schemas.URLCreate, request: Request, db: Session = Depends(get_db)):
    """Shorten a URL with optional custom alias and expiry."""
    if payload.custom_alias:
        if crud.get_url_by_code(db, payload.custom_alias):
            raise HTTPException(status_code=409, detail="Custom alias already taken")
        code = payload.custom_alias
    else:
        code = crud.generate_unique_code(db)

    url = crud.create_url(db, payload, code)
    return schemas.URLResponse(
        id=url.id,
        original_url=url.original_url,
        short_code=url.short_code,
        short_url=f"{BASE_URL}/{url.short_code}",
        clicks=url.clicks,
        is_active=url.is_active,
        expires_at=url.expires_at,
        created_at=url.created_at,
    )


@app.get("/{short_code}", tags=["Redirect"])
def redirect(short_code: str, request: Request, db: Session = Depends(get_db)):
    """Redirect to original URL and record click analytics."""
    url = crud.get_url_by_code(db, short_code)
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")
    if not url.is_active:
        raise HTTPException(status_code=410, detail="This link has been deactivated")
    if url.expires_at and url.expires_at < datetime.utcnow():
        raise HTTPException(status_code=410, detail="This link has expired")

    crud.record_click(db, url, request)
    return RedirectResponse(url=url.original_url, status_code=307)


@app.get("/urls/all", response_model=list[schemas.URLResponse], tags=["URLs"])
def list_urls(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """List all shortened URLs."""
    urls = crud.get_all_urls(db, skip=skip, limit=limit)
    return [
        schemas.URLResponse(
            **{k: v for k, v in u.__dict__.items() if not k.startswith("_")},
            short_url=f"{BASE_URL}/{u.short_code}",
        )
        for u in urls
    ]


@app.get("/urls/{short_code}", response_model=schemas.URLResponse, tags=["URLs"])
def get_url_info(short_code: str, db: Session = Depends(get_db)):
    """Get metadata about a short URL without redirecting."""
    url = crud.get_url_by_code(db, short_code)
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return schemas.URLResponse(
        **{k: v for k, v in url.__dict__.items() if not k.startswith("_")},
        short_url=f"{BASE_URL}/{url.short_code}",
    )


@app.patch("/urls/{short_code}/deactivate", response_model=schemas.URLResponse, tags=["URLs"])
def deactivate_url(short_code: str, db: Session = Depends(get_db)):
    """Deactivate a shortened URL."""
    url = crud.toggle_url(db, short_code, active=False)
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return schemas.URLResponse(
        **{k: v for k, v in url.__dict__.items() if not k.startswith("_")},
        short_url=f"{BASE_URL}/{url.short_code}",
    )


@app.delete("/urls/{short_code}", status_code=204, tags=["URLs"])
def delete_url(short_code: str, db: Session = Depends(get_db)):
    if not crud.delete_url(db, short_code):
        raise HTTPException(status_code=404, detail="Short URL not found")


# ─── Analytics ───────────────────────────────────────────────────────────────

@app.get("/analytics/{short_code}", response_model=schemas.URLAnalytics, tags=["Analytics"])
def get_analytics(short_code: str, db: Session = Depends(get_db)):
    """Full click analytics for a shortened URL."""
    url = crud.get_url_by_code(db, short_code)
    if not url:
        raise HTTPException(status_code=404, detail="Short URL not found")
    clicks = crud.get_click_details(db, url.id)
    return schemas.URLAnalytics(
        short_code=short_code,
        original_url=url.original_url,
        total_clicks=url.clicks,
        clicks_by_day=crud.clicks_by_day(db, url.id),
        top_referrers=crud.top_referrers(db, url.id),
        recent_clicks=clicks[:20],
    )


@app.get("/stats/global", tags=["Analytics"])
def global_stats(db: Session = Depends(get_db)):
    return crud.global_stats(db)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8002, reload=True)
