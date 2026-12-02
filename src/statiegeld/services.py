"""Core domain logic: products, scan sessions and deposit totals."""

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from statiegeld import openfoodfacts
from statiegeld.models import Product, ProductType, Scan
from statiegeld.models import Session as ScanSession


@dataclass(frozen=True, slots=True)
class Totals:
    cans: int = 0
    bottles: int = 0
    unknown: int = 0

    @classmethod
    def from_counts(cls, counts: Mapping[ProductType, int]) -> Totals:
        return cls(
            cans=counts.get(ProductType.CAN, 0),
            bottles=counts.get(ProductType.BOTTLE, 0),
            unknown=counts.get(ProductType.UNKNOWN, 0),
        )

    @property
    def cans_amount(self) -> Decimal:
        return self.cans * ProductType.CAN.deposit

    @property
    def bottles_amount(self) -> Decimal:
        return self.bottles * ProductType.BOTTLE.deposit

    @property
    def total(self) -> Decimal:
        return self.cans_amount + self.bottles_amount


@dataclass(frozen=True, slots=True)
class SessionSummary:
    session: ScanSession
    totals: Totals


def get_product(db: Session, barcode: str) -> Product | None:
    return db.scalar(select(Product).where(Product.barcode == barcode))


def list_products(db: Session) -> list[Product]:
    return list(db.scalars(select(Product).order_by(Product.name)))


def find_or_lookup_product(db: Session, barcode: str) -> Product:
    """Find a product in the DB, else look it up via Open Food Facts, else store it as UNKNOWN."""
    if product := get_product(db, barcode):
        return product

    result = openfoodfacts.lookup(barcode)
    product = Product(
        barcode=barcode,
        name=result.name if result else f"Unknown ({barcode})",
        type=result.type if result else ProductType.UNKNOWN,
    )
    db.add(product)
    try:
        db.commit()
    except IntegrityError:
        # A concurrent scan of the same new barcode won the race; use its row.
        db.rollback()
        product = get_product(db, barcode)
        if product is None:
            raise
    return product


def add_product(db: Session, barcode: str, name: str, product_type: ProductType) -> bool:
    """Add a product unless the barcode already exists; returns whether it was added."""
    if get_product(db, barcode):
        return False
    db.add(Product(barcode=barcode, name=name, type=product_type))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return False
    return True


def get_or_create_active_session(db: Session) -> ScanSession:
    active = select(ScanSession).where(ScanSession.is_active.is_(True))
    if session := db.scalar(active):
        return session

    session = ScanSession()
    db.add(session)
    try:
        db.commit()
    except IntegrityError:
        # The partial unique index rejected a second active session created concurrently.
        db.rollback()
        return db.scalars(active).one()
    return session


def close_active_session(db: Session) -> None:
    session = db.scalar(select(ScanSession).where(ScanSession.is_active.is_(True)))
    if session is None:
        return
    session.is_active = False
    session.closed_at = datetime.now(UTC)
    db.commit()


def record_scan(db: Session, barcode: str) -> Product:
    session = get_or_create_active_session(db)
    product = find_or_lookup_product(db, barcode)
    db.add(Scan(session_id=session.id, product_id=product.id))
    db.commit()
    return product


def session_totals(db: Session, session_id: int) -> Totals:
    rows = db.execute(
        select(Product.type, func.count())
        .select_from(Scan)
        .join(Scan.product)
        .where(Scan.session_id == session_id)
        .group_by(Product.type)
    )
    return Totals.from_counts(dict(rows.all()))


def closed_session_summaries(db: Session) -> list[SessionSummary]:
    sessions = db.scalars(
        select(ScanSession)
        .where(ScanSession.is_active.is_(False))
        .order_by(ScanSession.closed_at.desc())
    ).all()
    rows = db.execute(
        select(Scan.session_id, Product.type, func.count())
        .join(Scan.product)
        .join(Scan.session)
        .where(ScanSession.is_active.is_(False))
        .group_by(Scan.session_id, Product.type)
    )
    counts: dict[int, Counter[ProductType]] = {}
    for session_id, product_type, count in rows:
        counts.setdefault(session_id, Counter())[product_type] = count
    return [
        SessionSummary(session=s, totals=Totals.from_counts(counts.get(s.id, Counter())))
        for s in sessions
    ]


def unknown_product_ids(db: Session) -> list[int]:
    return list(db.scalars(select(Product.id).where(Product.type == ProductType.UNKNOWN)))
