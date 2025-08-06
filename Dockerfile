FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \
        ca-certificates && \
    rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

RUN groupadd -r speedtest && useradd -r -g speedtest -m speedtest

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv pip install --system speedtest-cli prometheus-client

COPY main.py ./

RUN chown -R speedtest:speedtest /app

USER speedtest

ENV PYTHONUNBUFFERED=1
ENV PROMETHEUS_PORT=8000
ENV SPEEDTEST_INTERVAL=300

EXPOSE 8000

HEALTHCHECK --interval=60s --timeout=30s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:${PROMETHEUS_PORT}/metrics || exit 1

CMD ["python3", "main.py"]