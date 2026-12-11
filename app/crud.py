"""Database operations (CRUD). Kept separate from the routes so the API
layer stays thin: routes handle HTTP, these functions handle the database.
"""

from sqlalchemy.orm import Session

from . import models, schemas


def get_product(db: Session, product_id: int) -> models.Product | None:
    return db.query(models.Product).filter(models.Product.id == product_id).first()


def list_products(db: Session, skip: int = 0, limit: int = 100) -> list[models.Product]:
    return db.query(models.Product).offset(skip).limit(limit).all()


def create_product(db: Session, data: schemas.ProductCreate) -> models.Product:
    product = models.Product(
        name=data.name,
        category=data.category,
        url=str(data.url),
        store=data.store,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(
    db: Session, product: models.Product, data: schemas.ProductUpdate
) -> models.Product:
    # Only fields the client actually sent are changed (partial update).
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, str(value) if field == "url" else value)
    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, product: models.Product) -> None:
    db.delete(product)  # prices go too, via cascade on the relationship
    db.commit()


def add_price(db: Session, product: models.Product, data: schemas.PriceCreate) -> models.Price:
    # Only pass collected_at when the client sent one; otherwise the
    # column default (now, UTC) applies. Passing None would store NULL.
    kwargs = {"product_id": product.id, "value": data.value}
    if data.collected_at is not None:
        kwargs["collected_at"] = data.collected_at
    price = models.Price(**kwargs)
    db.add(price)
    db.commit()
    db.refresh(price)
    return price


def list_prices(db: Session, product_id: int, skip: int = 0, limit: int = 100) -> list[models.Price]:
    return (
        db.query(models.Price)
        .filter(models.Price.product_id == product_id)
        .order_by(models.Price.collected_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def latest_price(db: Session, product_id: int) -> float | None:
    """Most recent price value for a product, or None if never collected."""
    row = (
        db.query(models.Price)
        .filter(models.Price.product_id == product_id)
        .order_by(models.Price.collected_at.desc(), models.Price.id.desc())
        .first()
    )
    return row.value if row else None
