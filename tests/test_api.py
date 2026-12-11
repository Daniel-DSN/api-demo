"""API tests with FastAPI's TestClient (no live server needed).

Each test gets a fresh in-memory SQLite database, so tests never touch
the real prices.db file and never interfere with each other.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models
from app.database import Base, get_db
from app.main import app

# One shared in-memory DB for the whole test session. StaticPool keeps the
# same connection alive, otherwise ":memory:" would be empty per connection.
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_db():
    """Empty both tables before every test."""
    db = TestingSessionLocal()
    db.query(models.Price).delete()
    db.query(models.Product).delete()
    db.commit()
    db.close()
    yield


def make_product(name="Wireless Mouse", price=None):
    """Helper: create a product via the API; optionally add one price."""
    payload = {
        "name": name,
        "category": "electronics",
        "url": "https://example.com/mouse",
        "store": "Example Store",
    }
    response = client.post("/products", json=payload)
    assert response.status_code == 201, response.text
    product = response.json()
    if price is not None:
        client.post(f"/products/{product['id']}/prices", json={"value": price})
    return product


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_product():
    product = make_product()
    assert product["id"] > 0
    assert product["name"] == "Wireless Mouse"
    assert product["category"] == "electronics"
    assert product["store"] == "Example Store"
    assert product["latest_price"] is None  # no prices yet


def test_create_product_invalid_url():
    response = client.post(
        "/products",
        json={"name": "Bad", "category": "x", "url": "not-a-url", "store": "S"},
    )
    assert response.status_code == 422  # Pydantic validation error


def test_list_products_and_pagination():
    make_product("Product A")
    make_product("Product B")
    make_product("Product C")

    all_products = client.get("/products")
    assert all_products.status_code == 200
    assert len(all_products.json()) == 3

    page = client.get("/products?skip=1&limit=1")
    assert len(page.json()) == 1
    assert page.json()[0]["name"] == "Product B"


def test_get_product_by_id():
    product = make_product()
    response = client.get(f"/products/{product['id']}")
    assert response.status_code == 200
    assert response.json()["name"] == "Wireless Mouse"


def test_get_product_not_found():
    response = client.get("/products/9999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"


def test_update_product():
    product = make_product()
    response = client.put(
        f"/products/{product['id']}", json={"name": "Gaming Mouse", "store": "New Store"}
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Gaming Mouse"
    assert response.json()["store"] == "New Store"
    assert response.json()["category"] == "electronics"  # untouched field kept


def test_delete_product():
    product = make_product()
    response = client.delete(f"/products/{product['id']}")
    assert response.status_code == 204
    assert client.get(f"/products/{product['id']}").status_code == 404


def test_add_price_and_history():
    product = make_product()
    r1 = client.post(f"/products/{product['id']}/prices", json={"value": 199.90})
    r2 = client.post(f"/products/{product['id']}/prices", json={"value": 149.90})
    assert r1.status_code == 201
    assert r2.status_code == 201

    history = client.get(f"/products/{product['id']}/prices")
    assert history.status_code == 200
    values = [p["value"] for p in history.json()]
    assert values == [149.90, 199.90]  # newest first

    # latest_price shows up on the product itself
    assert client.get(f"/products/{product['id']}").json()["latest_price"] == 149.90


def test_add_price_to_missing_product():
    response = client.post("/products/9999/prices", json={"value": 10.0})
    assert response.status_code == 404


def test_price_change():
    product = make_product()
    client.post(f"/products/{product['id']}/prices", json={"value": 200.0})
    client.post(f"/products/{product['id']}/prices", json={"value": 150.0})

    response = client.get(f"/products/{product['id']}/price-change")
    assert response.status_code == 200
    body = response.json()
    assert body["current_price"] == 150.0
    assert body["previous_price"] == 200.0
    assert body["change"] == -50.0
    assert body["change_percent"] == -25.0
    assert "down" in body["message"]


def test_price_change_not_enough_data():
    product = make_product(price=99.90)
    response = client.get(f"/products/{product['id']}/price-change")
    assert response.status_code == 200
    body = response.json()
    assert body["current_price"] == 99.90
    assert body["change"] is None
    assert body["change_percent"] is None
