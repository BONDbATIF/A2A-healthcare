FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY shared /app/shared
COPY research_agent /app/research_agent
RUN pip install --no-cache-dir .

EXPOSE 8002
CMD ["uvicorn", "research_agent.main:app", "--host", "0.0.0.0", "--port", "8002"]
