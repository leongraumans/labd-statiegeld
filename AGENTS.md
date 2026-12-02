# Agents

## Project context

This is a deposit refund (statiegeld) tracking app for Lab Digital, built with FastAPI + SQLite. It runs on a Raspberry Pi with a USB barcode scanner. The web UI is only used once a month to print an overview.

## Architecture decisions

- **No async SQLAlchemy** — single user app on a Pi, sync is simpler
- **No Alembic** — delete DB + re-seed on schema changes
- **No Docker** — runs directly with uv on the Pi
- **ProductType enum** — CAN (0.15), BOTTLE (0.25), UNKNOWN (0.00). Deposit is a `Decimal` derived from type, not stored separately
- **Sync route handlers** — routes are plain `def` so blocking DB and HTTP calls run in the threadpool
- **Single uvicorn worker** — the app keeps no shared state, and one worker suits the Pi
- **Open Food Facts** — free API for product lookup. Falls back to UNKNOWN if product can't be classified
- **SQLAdmin** — Django-style admin panel with authentication

## Key files

- `src/statiegeld/main.py` — FastAPI app, routes, templating filters
- `src/statiegeld/services.py` — core logic: product lookup, scan sessions, deposit totals
- `src/statiegeld/admin.py` / `auth.py` — SQLAdmin views and optional login
- `src/statiegeld/models.py` — typed SQLAlchemy models with ProductType enum
- `src/statiegeld/schemas.py` — Pydantic request/response models and barcode validation
- `src/statiegeld/openfoodfacts.py` — product lookup + can/bottle classification
- `src/statiegeld/config.py` — pydantic-settings `Settings`, read from env / `.env`

## Conventions

- Code and comments in English
- Frontend UI text in Dutch (session overview page) and English (other pages)
- Lab Digital branding: black background, #02ff5d green accent, Archivo font
- All timestamps stored as UTC, displayed in Europe/Amsterdam timezone
- A Jinja context processor injects the unknown product count on every page
- Money is `Decimal`; render it with the `euro` template filter

## Running

```bash
task install    # install deps
task dev        # start server
task fake-scan  # simulate scans
task check      # ruff + ty + pytest
```

## Testing changes

1. `rm -f statiegeld.db` to reset
2. `task dev` starts server with auto-reload
3. `task scan -- --barcode <ean>` to test individual barcodes
4. Check `/admin` for data inspection (login only when ADMIN_USERNAME/ADMIN_PASSWORD are set)
5. `task check` before committing
