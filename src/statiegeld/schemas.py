from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, Field, PlainSerializer, StringConstraints

from statiegeld.models import ProductType

# UPC-E (6 or 8), EAN-8, UPC-A, EAN-13 and GTIN-14; ASCII digits only.
BARCODE_PATTERN = r"^[0-9]{6,14}$"

Barcode = Annotated[str, StringConstraints(strip_whitespace=True, pattern=BARCODE_PATTERN)]


class ScanRequest(BaseModel):
    barcode: Barcode


class ScanResponse(BaseModel):
    status: str = "ok"
    product: str
    type: ProductType
    # Serialized as a JSON number to keep the API contract the scanner clients rely on.
    deposit: Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class ProductForm(BaseModel):
    barcode: Barcode
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    type: ProductType = Field(default=ProductType.UNKNOWN)
