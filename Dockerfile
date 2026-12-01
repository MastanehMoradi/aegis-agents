
# -----------------------------
# Stage 1: Build dependencies
# -----------------------------
FROM python:3.12-slim AS builder

ENV POETRY_VERSION=2.1.3 \
    POETRY_VIRTUALENVS_CREATE=false \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN pip install --no-cache-dir "poetry==$POETRY_VERSION"

# Copy dependency definitions first.
# Docker can cache this layer when application code changes.
COPY pyproject.toml poetry.lock ./

# Install production dependencies, without installing the project itself.
RUN poetry install --only main --no-root --no-interaction --no-ansi


# -----------------------------
# Stage 2: Runtime
# -----------------------------
FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

# Copy installed Python packages and executables.
COPY --from=builder /usr/local/lib/python3.12/site-packages \
    /usr/local/lib/python3.12/site-packages

COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application source code.
COPY src/ ./src/

# Create a non-root user.
RUN useradd --create-home --uid 10001 aegis \
    && mkdir -p /app/data \
    && chown -R aegis:aegis /app

USER aegis

EXPOSE 8000

# Adjust this import path to your actual FastAPI application.
CMD ["uvicorn", "aegis.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
