FROM docker.io/library/python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    ANONYMIZED_TELEMETRY=FALSE \
    HOME=/tmp

WORKDIR /app
RUN groupadd --gid 10001 app && useradd --uid 10001 --gid 10001 app

COPY requirements.txt ./
RUN --mount=type=cache,target=/tmp/.cache/pip pip install --no-compile --prefer-binary -r requirements.txt

COPY --chown=10001:10001 rag/app ./rag/app
COPY --chown=10001:10001 rag/data/uploads ./rag/data/uploads
COPY --chown=10001:10001 rag/tests ./rag/tests
COPY --chown=10001:10001 prepare-index.py ./
RUN ln -s /runtime/vector_db ./rag/data/vector_db
USER 10001:10001
RUN python -m unittest discover -s rag/tests

EXPOSE 8000
CMD ["uvicorn", "rag.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
