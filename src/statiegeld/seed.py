import logging

from sqlalchemy import select

from statiegeld.database import SessionLocal, init_db
from statiegeld.models import Product, ProductType

logger = logging.getLogger(__name__)

KNOWN_PRODUCTS = [
    # Cans (€0.15)
    ("5449000000996", "Coca-Cola 33cl can", ProductType.CAN),
    ("5449000131805", "Coca-Cola Zero 33cl can", ProductType.CAN),
    ("5449000014535", "Fanta Orange 33cl can", ProductType.CAN),
    ("5449000009067", "Sprite 33cl can", ProductType.CAN),
    ("8714800011662", "Heineken 33cl can", ProductType.CAN),
    ("8712000032678", "Amstel 33cl can", ProductType.CAN),
    ("5060466515826", "Monster Energy 50cl can", ProductType.CAN),
    ("90162909", "Red Bull 25cl can", ProductType.CAN),
    ("8718452098057", "AH Pilsener 33cl can", ProductType.CAN),
    ("5449000054227", "Coca-Cola Cherry 33cl can", ProductType.CAN),
    ("8710398533647", "Grolsch Radler 33cl can", ProductType.CAN),
    ("5449000131300", "Fanta Zero 33cl can", ProductType.CAN),
    # Bottles (€0.25)
    ("5449000000439", "Coca-Cola 1L bottle", ProductType.BOTTLE),
    ("5449000000453", "Coca-Cola 1.5L bottle", ProductType.BOTTLE),
    ("5449000014559", "Fanta Orange 1.5L bottle", ProductType.BOTTLE),
    ("5449000009081", "Sprite 1.5L bottle", ProductType.BOTTLE),
    ("8715600221237", "Spa Rood 1L bottle", ProductType.BOTTLE),
    ("5000112659580", "Chaudfontaine 1L bottle", ProductType.BOTTLE),
    ("5449000131812", "Coca-Cola Zero 1.5L bottle", ProductType.BOTTLE),
    ("8710398170095", "Grolsch Premium Pilsner bottle", ProductType.BOTTLE),
]


def seed() -> int:
    """Insert the known products that are missing; returns how many were added."""
    init_db()
    with SessionLocal() as db:
        existing = set(db.scalars(select(Product.barcode)))
        missing = [
            Product(barcode=barcode, name=name, type=product_type)
            for barcode, name, product_type in KNOWN_PRODUCTS
            if barcode not in existing
        ]
        db.add_all(missing)
        db.commit()
    logger.info(
        "%d products added (%d already existed)", len(missing), len(KNOWN_PRODUCTS) - len(missing)
    )
    return len(missing)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    seed()


if __name__ == "__main__":
    main()
