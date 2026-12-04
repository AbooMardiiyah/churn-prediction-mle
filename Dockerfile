FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-serving.txt .

# Keep completed downloads across builds and retry interrupted downloads.
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install --upgrade --timeout 120 --retries 10 "pip>=25.2,<27" \
    && python -m pip install --timeout 120 --retries 10 --resume-retries 10 \
        -r requirements-serving.txt

COPY src ./src

COPY models/week5_serving ./models/week5_serving

ENV CHURN_PROJECT_ROOT=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

RUN useradd --create-home appuser

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["python", "-m", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
