# Sandbox for running Python benchmark tests (and, from phase 2, agent candidates).
# The base is pinned by digest; Python packages are pinned in requirements-harness.txt.
FROM python:3.12-slim@sha256:191083cdf6c7bda8c76158983163ead5d5cf7b77cf3033e805bb0f5296f51b4b

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONHASHSEED=0 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements-harness.txt requirements-oracles.txt /tmp/
RUN pip install -r /tmp/requirements-harness.txt -r /tmp/requirements-oracles.txt \
    && rm /tmp/requirements-*.txt \
    && useradd --create-home --uid 1000 runner

USER runner
WORKDIR /work
