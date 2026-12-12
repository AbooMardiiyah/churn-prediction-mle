# Builder stages download verified wheels; final images install them offline.
ARG PYTHON_IMAGE=python:3.12-slim
FROM ${PYTHON_IMAGE} AS common-wheels
WORKDIR /build
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip install --upgrade --timeout 120 --retries 10 "pip>=25.2,<27"
COPY requirements-common.lock .
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip wheel --only-binary=:all: --require-hashes --timeout 120 \
    --retries 10 --resume-retries 10 --wheel-dir=/wheels -r requirements-common.lock

FROM common-wheels AS api-wheels
COPY requirements-serving.lock .
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip wheel --only-binary=:all: --require-hashes --timeout 120 \
    --retries 10 --resume-retries 10 --find-links=/wheels --wheel-dir=/wheels \
    -r requirements-serving.lock

FROM common-wheels AS frontend-wheels
COPY requirements-ui.lock .
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m pip wheel --only-binary=:all: --require-hashes --timeout 120 \
    --retries 10 --resume-retries 10 --find-links=/wheels --wheel-dir=/wheels \
    -r requirements-ui.lock

FROM ${PYTHON_IMAGE} AS shared-runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements-common.lock /tmp/requirements-common.lock
COPY scripts/prune_runtime.py /usr/local/bin/prune-runtime.py
RUN --mount=from=common-wheels,source=/wheels,target=/wheels \
    python -m pip install --no-index --no-compile --require-hashes \
    --find-links=/wheels -r /tmp/requirements-common.lock \
    && python -m pip check \
    && python /usr/local/bin/prune-runtime.py
RUN useradd --create-home appuser

FROM shared-runtime AS frontend
COPY requirements-ui.lock /tmp/requirements-ui.lock
RUN --mount=from=frontend-wheels,source=/wheels,target=/wheels \
    python -m pip install --no-index --no-compile --require-hashes \
    --find-links=/wheels -r /tmp/requirements-ui.lock \
    && python -m pip check \
    && python /usr/local/bin/prune-runtime.py
COPY src/__init__.py ./src/__init__.py
COPY src/api/__init__.py src/api/schemas.py ./src/api/
COPY src/ui ./src/ui
COPY .streamlit ./.streamlit
USER appuser
EXPOSE 8501
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3)"
CMD ["python", "-m", "streamlit", "run", "src/ui/app.py", "--server.address=0.0.0.0", "--server.port=8501"]

# Keep API last so a plain `docker build .` still builds the backend.
FROM shared-runtime AS api
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
COPY requirements-serving.lock /tmp/requirements-serving.lock
RUN --mount=from=api-wheels,source=/wheels,target=/wheels \
    python -m pip install --no-index --no-compile --require-hashes \
    --find-links=/wheels -r /tmp/requirements-serving.lock \
    && python -m pip check \
    && python /usr/local/bin/prune-runtime.py
COPY src/__init__.py ./src/__init__.py
COPY src/api ./src/api
COPY src/utils ./src/utils
COPY src/feature_pipeline/__init__.py src/feature_pipeline/preprocess.py ./src/feature_pipeline/
COPY src/inference_pipeline ./src/inference_pipeline
COPY models/week5_serving ./models/week5_serving
ENV CHURN_PROJECT_ROOT=/app
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["python", "-m", "uvicorn", "src.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
