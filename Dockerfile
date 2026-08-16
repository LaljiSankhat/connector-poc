FROM python:3.12-slim AS builder

WORKDIR /app

# Install uv for dependency resolution
RUN pip install uv

# Copy dependency files and project structure needed for uv sync
COPY pyproject.toml uv.lock* README.md ./
COPY src/ ./src/
RUN uv sync --frozen --no-dev

FROM python:3.12-slim

RUN adduser --disabled-password --gecos "" appuser

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv
# Copy application code
COPY src/ ./src/
COPY main.py ./
COPY alembic.ini ./
COPY README.md ./

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app"

USER appuser

EXPOSE 8080

# Run migrations then start the app
ENTRYPOINT ["sh", "-c", "python main.py migrate && exec \"$@\"", "--"]
CMD ["python", "main.py", "run"]
