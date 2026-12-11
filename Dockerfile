# syntax=docker/dockerfile:1
FROM python:3.12-slim

WORKDIR /code

# Install dependencies first (cached unless requirements.txt changes)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

# SQLite file lives in /code/data (mounted as a volume in docker-compose.yml)
ENV DATABASE_URL=sqlite:///./data/prices.db

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
