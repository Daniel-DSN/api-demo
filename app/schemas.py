"""Pydantic schemas: what the API accepts and returns.

Rule of thumb:
- ``*Create`` / ``*Update``: input from the client (validated by FastAPI).
- ``*Out``: output to the client (``orm_mode`` / ``from_attributes`` lets
  FastAPI build them straight from SQLAlchemy model instances).
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


class PriceCreate(BaseModel):
    """Body for POST /products/{id}/prices."""

    value: float = Field(..., gt=0, description="Price observed, must be > 0")
    collected_at: datetime | None = Field(
        default=None, description="When the price was collected; defaults to now"
    )


class PriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    value: float
    collected_at: datetime


class ProductCreate(BaseModel):
    """Body for POST /products."""

    name: str = Field(..., min_length=1, max_length=200)
    category: str = Field(default="general", max_length=100)
    url: HttpUrl  # Pydantic validates that this is a real URL
    store: str = Field(..., min_length=1, max_length=200)


class ProductUpdate(BaseModel):
    """Body for PUT /products/{id} — every field optional (partial update)."""

    name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, max_length=100)
    url: HttpUrl | None = None
    store: str | None = Field(default=None, min_length=1, max_length=200)


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    url: str
    store: str
    created_at: datetime
    # Latest known price, if any — handy for list views.
    latest_price: float | None = None


class PriceChangeOut(BaseModel):
    """Response of GET /products/{id}/price-change."""

    product_id: int
    current_price: float | None
    previous_price: float | None
    change: float | None = Field(
        default=None, description="current - previous, in currency units"
    )
    change_percent: float | None = Field(
        default=None, description="(current - previous) / previous * 100"
    )
    message: str
