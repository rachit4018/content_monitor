# ContentWatch — Content Monitoring & Flagging System

A Django + DRF backend that ingests external content, scores keyword matches, and supports a human review workflow with suppression logic. Includes a standalone HTML frontend dashboard.

---

## Table of Contents

- [Project Structure](#project-structure)
- [Setup & Installation](#setup--installation)
- [Running the App](#running-the-app)
- [Using the Frontend](#using-the-frontend)
- [API Reference](#api-reference)
- [Sample curl Commands](#sample-curl-commands)
- [Suppression Logic](#suppression-logic)
- [Data Source](#data-source)
- [Scoring Logic](#scoring-logic)
- [Assumptions & Trade-offs](#assumptions--trade-offs)
- [Bonus Work Completed](#bonus-work-completed)

---

## Project Structure

```
content_monitor/
├── core/
│   ├── settings.py
│   └── urls.py
├── monitor/
│   ├── models.py         # Keyword, ContentItem, Flag
│   ├── serializers.py    # DRF serializers
│   ├── services.py       # Scoring + suppression logic
│   ├── fetcher.py        # Mock data loader
│   ├── views.py          # Thin API views
│   └── urls.py
├── index.html            # Standalone frontend dashboard
├── manage.py
└── requirements.txt
```

---

## Setup & Installation

**Requirements:** Python 3.10+

### 1. Clone the repository

```bash
git clone https://github.com/your-username/content-monitor.git
cd content-monitor
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

`requirements.txt`:
```
django>=4.2
djangorestframework>=3.14
django-cors-headers>=4.3
```

### 4. Apply migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

---

## Running the App

```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000`.

### Enable CORS (required for the frontend)

Add the following to `core/settings.py`:

```python
INSTALLED_APPS = [
    ...
    'corsheaders',
    'rest_framework',
    'monitor',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',  # must be at the top
    ...
]

CORS_ALLOW_ALL_ORIGINS = True  # for local development only
```

---

## Using the Frontend

Open `index.html` directly in your browser — no build step or server required.

```bash
open index.html       # macOS
start index.html      # Windows
xdg-open index.html   # Linux
```

Make sure the Django server is running on `localhost:8000` before using the dashboard.

**What the dashboard does:**
- Add and view keywords (loaded from the API on startup)
- Trigger a scan and see live results
- Filter flags by status (Pending / Relevant / Irrelevant)
- Search flags by keyword name or content title
- Update flag status inline with instant API sync
- View stats (total, pending, relevant, irrelevant) with animated counters

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/keywords/` | List all keywords |
| `POST` | `/keywords/` | Create a keyword |
| `POST` | `/scan/` | Trigger a scan and generate flags |
| `GET` | `/flags/` | List all flags |
| `PATCH` | `/flags/{id}/` | Update a flag's review status |

### Request / Response Examples

**POST /keywords/**
```json
// Request
{ "name": "django" }

// Response 201
{ "id": 1, "name": "django" }

// Response 400 (duplicate)
{ "name": ["keyword with this name already exists."] }
```

**POST /scan/**
```json
// Response 200
{
  "flags_created_or_updated": 4,
  "suppressed": 1
}
```

**GET /flags/**
```json
[
  {
    "id": 1,
    "keyword": 1,
    "keyword_name": "django",
    "content_item": 2,
    "content_title": "Learn Django Fast",
    "content_source": "mock",
    "score": 100,
    "status": "pending"
  }
]
```

**PATCH /flags/1/**
```json
// Request
{ "status": "irrelevant" }

// Response 200
{ "id": 1, "status": "irrelevant", ... }
```

---

## Sample curl Commands

```bash
# List existing keywords
curl http://localhost:8000/keywords/

# Add keywords
curl -X POST http://localhost:8000/keywords/ \
  -H "Content-Type: application/json" \
  -d '{"name": "python"}'

curl -X POST http://localhost:8000/keywords/ \
  -H "Content-Type: application/json" \
  -d '{"name": "django"}'

curl -X POST http://localhost:8000/keywords/ \
  -H "Content-Type: application/json" \
  -d '{"name": "automation"}'

curl -X POST http://localhost:8000/keywords/ \
  -H "Content-Type: application/json" \
  -d '{"name": "data pipeline"}'

# Trigger a scan
curl -X POST http://localhost:8000/scan/

# View all flags
curl http://localhost:8000/flags/

# Mark a flag as relevant
curl -X PATCH http://localhost:8000/flags/1/ \
  -H "Content-Type: application/json" \
  -d '{"status": "relevant"}'

# Mark a flag as irrelevant (triggers suppression on next scan)
curl -X PATCH http://localhost:8000/flags/1/ \
  -H "Content-Type: application/json" \
  -d '{"status": "irrelevant"}'

# Run scan again — irrelevant flag above will be suppressed
curl -X POST http://localhost:8000/scan/
```

---

## Suppression Logic

This is the core business rule of the system.

**Rule:** If a flag was marked `irrelevant`, it must not reappear on future scans — *unless* the underlying content item has changed since it was marked irrelevant.

**Implementation:**

1. When a flag is marked `irrelevant` via `PATCH /flags/{id}/`, the view snapshots `content_item.last_updated` into a `Flag.content_snapshot_time` field.

2. On every scan, before creating or updating a flag, `services.py` checks:
   ```
   if flag.status == 'irrelevant'
     AND content_item.last_updated <= flag.content_snapshot_time
   → skip (suppress) this flag
   ```

3. If `content_item.last_updated` advances past `content_snapshot_time` (i.e. the content was updated after the reviewer dismissed it), the flag is re-surfaced with `status` reset to `pending`.

**What counts as a content change:**
`ContentItem.last_updated` is the sole signal. This field is set by the data source (mock or API). If the content is re-ingested with a newer timestamp, it is treated as changed.

---

## Data Source

**This project uses a mock JSON dataset** (not a live API). This choice was intentional to keep the project self-contained and runnable without API keys.

The mock data lives in `monitor/fetcher.py`:

```python
MOCK_DATA = [
    {"title": "Learn Django Fast",      "body": "Django is a powerful Python framework",     "source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
    {"title": "Cooking Tips",           "body": "Best recipes for beginners",                "source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
    {"title": "Automation in Python",   "body": "Automate tasks with Python scripts",        "source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
    {"title": "Building a Data Pipeline","body": "ETL workflows and data pipeline best practices","source": "mock", "last_updated": "2026-03-20T10:00:00Z"},
]
```

To switch to a live API (e.g. NewsAPI), replace the `fetch_and_store_content()` function in `fetcher.py` with an HTTP call and map the response fields to `ContentItem`.

---

## Scoring Logic

Scoring is deterministic and easy to verify:

| Condition | Score |
|-----------|-------|
| Keyword exactly matches the full title | 100 |
| Keyword appears partially in the title | 70 |
| Keyword appears only in the body | 40 |
| No match | 0 (no flag created) |

Implemented in `monitor/services.py` → `compute_score()`.

---

## Assumptions & Trade-offs

| Area | Decision | Reason |
|------|----------|--------|
| **Database** | SQLite | Sufficient for local development; no setup required |
| **Data source** | Mock JSON | Keeps the project self-contained without API keys |
| **Auth** | None | Out of scope for this assignment |
| **Keyword uniqueness** | Enforced at DB level (`unique=True`) | Prevents silent duplicates; returns a clear 400 error |
| **Flag deduplication** | `unique_together = (keyword, content_item)` | One flag per keyword+content pair; re-scans update rather than duplicate |
| **Suppression signal** | `last_updated` only | Simple and deterministic; no content diffing needed |
| **CORS** | `CORS_ALLOW_ALL_ORIGINS = True` | Fine for local dev; should be restricted in production |
| **Background tasks** | Synchronous (no Celery) | Scan runs in-request; acceptable for small datasets |
| **Frontend** | Single `index.html` file | No build tooling needed; easy to open and demo |

---

## Bonus Work Completed

- **Flag deduplication** — `unique_together` on `(keyword, content_item)` prevents duplicate flags across multiple scans
- **Inline keyword name resolution** — `FlagSerializer` exposes `keyword_name`, `content_title`, and `content_source` as read-only fields so the frontend doesn't need to join data client-side
- **Frontend dashboard** — full HTML/CSS/JS UI with keyword management, scan triggering, flag review, filtering, search, and live stats
- **Duplicate keyword error handling** — the frontend parses Django's 400 response and shows a clear inline error message instead of a generic toast
