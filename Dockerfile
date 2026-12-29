FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY scripts ./scripts

RUN useradd --create-home appuser && mkdir -p /data && chown appuser /data
RUN chmod -R a+rX /app
USER appuser
CMD ["python", "-m", "rag_citation_checker", "demo"]
