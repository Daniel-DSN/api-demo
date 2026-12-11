# Price Tracker API

A small REST API that tracks products and their price history over time —
the same domain as my [pricehawk](https://github.com/Daniel-DSN/pricehawk)
price-monitoring project, rebuilt as a backend API.

## What this project proves

- **FastAPI** REST API: CRUD for products, price history, price-change endpoint
- **SQLAlchemy + SQLite**: two related tables (`products`, `prices`) with a
  foreign key and cascade delete; ready to switch to PostgreSQL via the
  `DATABASE_URL` environment variable (see `app/database.py`)
- **Pydantic validation**: invalid URLs and negative prices are rejected
  with `422`; missing products return `404`
- **Tests**: 12 tests with pytest + FastAPI `TestClient`, run on every push
  by GitHub Actions
- **Docker**: `Dockerfile` + `docker-compose.yml` included

## Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

- API: http://127.0.0.1:8000
- Interactive docs (Swagger UI): http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

### Use PostgreSQL instead of SQLite

```bash
export DATABASE_URL="postgresql+psycopg2://user:password@localhost:5432/prices"
# also add psycopg2-binary to requirements.txt
uvicorn app.main:app --reload
```

### Run with Docker

```bash
docker compose up --build
# API on http://127.0.0.1:8000 — the SQLite file is kept in a Docker volume
```

## Run the tests

```bash
pytest -v
```

## Project structure

```
app/
  main.py       # FastAPI app and all routes
  models.py     # SQLAlchemy models: Product, Price
  schemas.py    # Pydantic schemas (request/response validation)
  crud.py       # database operations, kept out of the routes
  database.py   # engine, session, DATABASE_URL handling
tests/
  test_api.py   # 12 tests: CRUD, prices, price change, 404s, health
```

## API examples (curl)

```bash
# Health check
curl http://127.0.0.1:8000/health

# Create a product
curl -X POST http://127.0.0.1:8000/products \
  -H "Content-Type: application/json" \
  -d '{"name": "Wireless Mouse", "category": "electronics",
       "url": "https://example.com/mouse", "store": "Example Store"}'

# List products (pagination: ?skip=0&limit=20)
curl "http://127.0.0.1:8000/products?skip=0&limit=20"

# Get one product
curl http://127.0.0.1:8000/products/1

# Update a product (partial update — only sent fields change)
curl -X PUT http://127.0.0.1:8000/products/1 \
  -H "Content-Type: application/json" \
  -d '{"name": "Gaming Mouse"}'

# Record a price
curl -X POST http://127.0.0.1:8000/products/1/prices \
  -H "Content-Type: application/json" \
  -d '{"value": 149.90}'

# Price history (newest first)
curl http://127.0.0.1:8000/products/1/prices

# Price change: current vs previous, with % change
curl http://127.0.0.1:8000/products/1/price-change

# Delete a product (also deletes its prices)
curl -X DELETE http://127.0.0.1:8000/products/1
```
