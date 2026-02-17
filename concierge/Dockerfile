FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY shared /app/shared
COPY concierge /app/concierge
RUN pip install --no-cache-dir .

EXPOSE 8000
CMD ["uvicorn", "concierge.main:app", "--host", "0.0.0.0", "--port", "8000"]
