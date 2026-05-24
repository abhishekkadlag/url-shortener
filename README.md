# URL Shortener

A production-ready URL shortening service built with **FastAPI** and **SQLAlchemy**, demonstrating core system design concepts: collision-resistant ID generation, redirect performance, click analytics, and expiry management.

## Tech Stack
- **FastAPI** — async REST API framework
- **SQLAlchemy + SQLite** — ORM (swap for PostgreSQL + Redis in prod)
- **Pydantic v2** — data validation

## Features
- Generate short codes (6-char base62, collision-resistant)
- Custom aliases with validation
- Link expiry with datetime support
- Click tracking with IP, user-agent, referrer logging
- Analytics: clicks by day, top referrers, global stats
- Deactivate/delete links
- HTTP 307 redirects (preserves HTTP method)

## Setup

```bash
pip install -r requirements.txt
python main.py
```

Visit `http://localhost:8002/docs` for interactive API docs.

## API Overview

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/shorten` | Create a short URL |
| GET | `/{short_code}` | Redirect to original URL |
| GET | `/urls/all` | List all short URLs |
| GET | `/urls/{short_code}` | Get URL metadata |
| PATCH | `/urls/{short_code}/deactivate` | Deactivate a URL |
| DELETE | `/urls/{short_code}` | Delete a URL |
| GET | `/analytics/{short_code}` | Full click analytics |
| GET | `/stats/global` | Global stats |

## Example

```bash
# Shorten a URL
curl -X POST http://localhost:8002/shorten \
  -H "Content-Type: application/json" \
  -d '{"original_url": "https://example.com/very/long/path"}'

# Response
{
  "short_code": "aB3xQz",
  "short_url": "http://localhost:8002/aB3xQz",
  "clicks": 0
}
```

## System Design Notes

- **Code generation**: Base62 (a-z, A-Z, 0-9), 6 chars = 56 billion combinations
- **Collision handling**: Retry loop with fallback to 8-char codes
- **Redirect strategy**: 307 (Temporary) preserves POST/PUT methods; use 301 for SEO caching in prod
- **Scaling path**: Replace SQLite with PostgreSQL, add Redis cache for hot URLs, use CDN for redirects
- **Analytics**: Async background tasks in prod to avoid blocking redirects

## Project Structure
```
url-shortener/
├── main.py        # FastAPI app and routes
├── database.py    # DB engine and session
├── models.py      # SQLAlchemy ORM models
├── schemas.py     # Pydantic schemas
├── crud.py        # DB operations and code generation
└── requirements.txt
```
