FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 UV_NO_PROGRESS=1 \
    PYTHONPATH=/app:/app/backend ARTIFACT_ROOT=/artifacts MPLCONFIGDIR=/tmp/retainiq-matplotlib \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
RUN pip install --no-cache-dir uv==0.13.9
COPY backend/pyproject.toml backend/uv.lock ./backend/
RUN uv sync --project backend --locked --no-dev --group data --group analysis --group modeling --python /usr/local/bin/python
COPY --chown=10001:10001 backend/retainiq ./backend/retainiq
COPY --chown=10001:10001 analytics ./analytics
COPY --chown=10001:10001 ml ./ml
USER 10001:10001
ENTRYPOINT ["/bin/sh", "/app/backend/retainiq/start-container.sh"]
EXPOSE 8002
CMD ["/app/backend/.venv/bin/python", "-m", "uvicorn", "retainiq.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8002", "--no-access-log"]
