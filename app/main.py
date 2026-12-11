"""Price tracker API — FastAPI + SQLAlchemy + SQLite.

Run with:  uvicorn app.main:app --reload
Docs at:   http://127.0.0.1:8000/docs  (interactive Swagger UI)
"""

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .database import Base, engine, get_db

# Create tables on startup (for a demo; real projects use Alembic migrations).
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Price Tracker API",
    description="Track products and their price history. "
    "A demo API built with FastAPI + SQLAlchemy + SQLite.",
    version="1.0.0",
)


def get_product_or_404(db: Session, product_id: int) -> models.Product:
    """Shared helper: fetch a product or raise the standard 404."""
    product = crud.get_product(db, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


def product_out(product: models.Product, db: Session) -> schemas.ProductOut:
    """Build the response, filling in the latest known price."""
    data = schemas.ProductOut.model_validate(product)
    data.latest_price = crud.latest_price(db, product.id)
    return data


@app.get("/health", tags=["meta"])
def health_check():
    """Health check — used by Docker and by monitoring to see if the API is up."""
    return {"status": "ok"}


@app.post("/products", response_model=schemas.ProductOut, status_code=201, tags=["products"])
def create_product(data: schemas.ProductCreate, db: Session = Depends(get_db)):
    product = crud.create_product(db, data)
    return product_out(product, db)


@app.get("/products", response_model=list[schemas.ProductOut], tags=["products"])
def list_products(
    skip: int = Query(default=0, ge=0, description="How many products to skip"),
    limit: int = Query(default=20, ge=1, le=100, description="Max products to return"),
    db: Session = Depends(get_db),
):
    """List products with simple pagination: ?skip=0&limit=20"""
    return [product_out(p, db) for p in crud.list_products(db, skip=skip, limit=limit)]


@app.get("/products/{product_id}", response_model=schemas.ProductOut, tags=["products"])
def get_product(product_id: int, db: Session = Depends(get_db)):
    return product_out(get_product_or_404(db, product_id), db)


@app.put("/products/{product_id}", response_model=schemas.ProductOut, tags=["products"])
def update_product(
    product_id: int, data: schemas.ProductUpdate, db: Session = Depends(get_db)
):
    product = get_product_or_404(db, product_id)
    return product_out(crud.update_product(db, product, data), db)


@app.delete("/products/{product_id}", status_code=204, tags=["products"])
def delete_product(product_id: int, db: Session = Depends(get_db)):
    crud.delete_product(db, get_product_or_404(db, product_id))
    return None  # 204 = No Content


@app.post(
    "/products/{product_id}/prices",
    response_model=schemas.PriceOut,
    status_code=201,
    tags=["prices"],
)
def add_price(product_id: int, data: schemas.PriceCreate, db: Session = Depends(get_db)):
    product = get_product_or_404(db, product_id)
    return crud.add_price(db, product, data)


@app.get(
    "/products/{product_id}/prices",
    response_model=list[schemas.PriceOut],
    tags=["prices"],
)
def list_prices(
    product_id: int,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Price history of a product, newest first."""
    get_product_or_404(db, product_id)
    return crud.list_prices(db, product_id, skip=skip, limit=limit)


@app.get(
    "/products/{product_id}/price-change",
    response_model=schemas.PriceChangeOut,
    tags=["prices"],
)
def price_change(product_id: int, db: Session = Depends(get_db)):
    """Current price vs. previous price, with absolute and % change.

    Needs at least 2 recorded prices; with 0 or 1 price the change fields
    are null and the message explains why.
    """
    get_product_or_404(db, product_id)
    prices = crud.list_prices(db, product_id, limit=2)

    if len(prices) < 2:
        return schemas.PriceChangeOut(
            product_id=product_id,
            current_price=prices[0].value if prices else None,
            previous_price=None,
            message="Not enough price data — record at least 2 prices.",
        )

    current, previous = prices[0].value, prices[1].value
    change = round(current - previous, 2)
    change_percent = round((current - previous) / previous * 100, 2) if previous else None
    return schemas.PriceChangeOut(
        product_id=product_id,
        current_price=current,
        previous_price=previous,
        change=change,
        change_percent=change_percent,
        message="Price went down" if change < 0 else "Price went up" if change > 0 else "Price unchanged",
    )
