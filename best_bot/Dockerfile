# syntax=docker/dockerfile:1.7
#
# Chipzen SDK starter Dockerfile (IP-protected).
# Multi-stage build compiles bot.py into a Cython .so module in the builder
# stage, then ships only the compiled binary and preflop_equity.json in the
# runtime stage. The runtime image contains no readable .py source for the
# strategy.
#
# Build:   docker build -t pot-odds-07:v1 .
# Export:  docker save pot-odds-07:v1 | gzip > pot-odds-07.tar.gz
# (run the export pipe in Git Bash or WSL; PowerShell corrupts the archive)

FROM python:3.12-slim@sha256:dd29372629eeba2dd003fd9e9d35a5b8236c44727875a0364254b5127af88e65 AS builder

WORKDIR /build

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "cython==3.0.*" "setuptools>=68"

COPY bot.py .

RUN cythonize -i bot.py && rm bot.py

FROM python:3.12-slim@sha256:dd29372629eeba2dd003fd9e9d35a5b8236c44727875a0364254b5127af88e65

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /bot

COPY requirements.txt .
RUN pip install -r requirements.txt \
    && find /usr/local/lib/python3.12 -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true \
    && find /usr/local/lib/python3.12 -type d -name tests -exec rm -rf {} + 2>/dev/null || true

COPY --from=builder /build/*.so /bot/
COPY preflop_equity.json /bot/

RUN groupadd --system --gid 10001 bot && \
    useradd --system --uid 10001 --gid bot --home-dir /bot --shell /usr/sbin/nologin bot && \
    chown -R bot:bot /bot && \
    find / -xdev -perm /6000 -type f -exec chmod a-s {} +
USER 10001

ENTRYPOINT ["python", "-c", "from bot import main; main()"]
