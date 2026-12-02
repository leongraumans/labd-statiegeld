from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from secrets import compare_digest
from typing import Annotated, Any
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from starlette.middleware.gzip import GZipMiddleware

from statiegeld import services
from statiegeld.admin import setup_admin
from statiegeld.config import get_settings
from statiegeld.database import SessionLocal, engine, get_db, init_db
from statiegeld.models import ProductType
from statiegeld.schemas import ProductForm, ScanRequest, ScanResponse
from statiegeld.seed import seed

BASE_DIR = Path(__file__).parent
TZ = ZoneInfo("Europe/Amsterdam")
NL_MONTHS = [
    "januari",
    "februari",
    "maart",
    "april",
    "mei",
    "juni",
    "juli",
    "augustus",
    "september",
    "oktober",
    "november",
    "december",
]
NL_WEEKDAYS = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"]

settings = get_settings()

DbSession = Annotated[Session, Depends(get_db)]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None]:
    settings.require_api_key()  # fail fast instead of rejecting every scan
    init_db()
    seed()
    yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(GZipMiddleware, minimum_size=500)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
setup_admin(app, engine, settings)


@app.middleware("http")
async def security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    if request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "public, max-age=86400"
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    return response


# --- Templating ---


def to_local(dt: datetime) -> datetime:
    """Convert a UTC datetime to Amsterdam local time; SQLite returns naive UTC values."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(TZ)


def nl_datetime(dt: datetime | None, *, weekday: bool = False) -> str:
    """Format a datetime in Dutch, e.g. "2 april 2026, 14:35" or "donderdag 2 april 2026, 14:35"."""
    if dt is None:
        return "-"
    local = to_local(dt)
    formatted = f"{local.day} {NL_MONTHS[local.month - 1]} {local.year}, {local:%H:%M}"
    return f"{NL_WEEKDAYS[local.weekday()]} {formatted}" if weekday else formatted


def euro(amount: Decimal) -> str:
    return f"€{amount:.2f}".replace(".", ",")


def unknown_products_context(_request: Request) -> dict[str, Any]:
    with SessionLocal() as db:
        ids = services.unknown_product_ids(db)
    return {"unknown_count": len(ids), "first_unknown_id": ids[0] if ids else None}


templates = Jinja2Templates(
    directory=BASE_DIR / "templates", context_processors=[unknown_products_context]
)
templates.env.filters["nl_datetime"] = nl_datetime
templates.env.filters["euro"] = euro


# --- HTML routes ---


@app.get("/")
def index() -> RedirectResponse:
    return RedirectResponse(url="/session", status_code=status.HTTP_302_FOUND)


@app.get("/session", response_class=HTMLResponse)
def session_page(request: Request, db: DbSession) -> HTMLResponse:
    active_session = services.get_or_create_active_session(db)
    return templates.TemplateResponse(
        request,
        "session.html",
        {
            "session": active_session,
            "totals": services.session_totals(db, active_session.id),
            "deposits": {t: t.deposit for t in ProductType},
            "now": datetime.now(UTC),
        },
    )


@app.post("/session/close")
def close_session(db: DbSession) -> RedirectResponse:
    services.close_active_session(db)
    return RedirectResponse(url="/session", status_code=status.HTTP_303_SEE_OTHER)


@app.get("/history", response_class=HTMLResponse)
def history_page(request: Request, db: DbSession) -> HTMLResponse:
    summaries = services.closed_session_summaries(db)
    return templates.TemplateResponse(request, "history.html", {"sessions": summaries})


@app.get("/products", response_class=HTMLResponse)
def products_page(request: Request, db: DbSession) -> HTMLResponse:
    return templates.TemplateResponse(
        request, "products.html", {"products": services.list_products(db)}
    )


@app.post("/products")
def add_product(form: Annotated[ProductForm, Form()], db: DbSession) -> RedirectResponse:
    services.add_product(db, form.barcode, form.name, form.type)
    return RedirectResponse(url="/products", status_code=status.HTTP_303_SEE_OTHER)


# --- JSON API for the scanner ---


def verify_api_key(x_api_key: Annotated[str, Header()]) -> None:
    expected = settings.require_api_key()
    if not compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")


@app.post("/api/scan", dependencies=[Depends(verify_api_key)])
def api_scan(scan_req: ScanRequest, db: DbSession) -> ScanResponse:
    product = services.record_scan(db, scan_req.barcode)
    return ScanResponse(product=product.name, type=product.type, deposit=product.deposit)
