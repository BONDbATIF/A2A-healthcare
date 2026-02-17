FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml /app/pyproject.toml
COPY shared /app/shared
COPY policy_agent /app/policy_agent
RUN pip install --no-cache-dir .

EXPOSE 8001
CMD ["uvicorn", "policy_agent.main:app", "--host", "0.0.0.0", "--port", "8001"]
