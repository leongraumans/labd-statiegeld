from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class ProductType(StrEnum):
    CAN = "can"
    BOTTLE = "bottle"
    UNKNOWN = "unknown"

    @property
    def deposit(self) -> Decimal:
        return DEPOSITS[self]


DEPOSITS: dict[ProductType, Decimal] = {
    ProductType.CAN: Decimal("0.15"),
    ProductType.BOTTLE: Decimal("0.25"),
    ProductType.UNKNOWN: Decimal("0.00"),
}


def utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    barcode: Mapped[str] = mapped_column(String(14), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(255))
    type: Mapped[ProductType] = mapped_column(Enum(ProductType))

    @property
    def deposit(self) -> Decimal:
        return self.type.deposit

    def __str__(self) -> str:
        return self.name


class Session(Base):
    __tablename__ = "sessions"
    # Guarantees at most one active session, even when scans and page loads race.
    __table_args__ = (
        Index(
            "ix_sessions_single_active",
            "is_active",
            unique=True,
            sqlite_where=text("is_active"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(default=True)

    scans: Mapped[list[Scan]] = relationship(
        back_populates="session", cascade="all, delete-orphan", passive_deletes=True
    )

    def __str__(self) -> str:
        return f"Session {self.id}"


class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(
        ForeignKey("sessions.id", ondelete="CASCADE"), index=True
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), index=True
    )
    scanned_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    session: Mapped[Session] = relationship(back_populates="scans")
    product: Mapped[Product] = relationship()
