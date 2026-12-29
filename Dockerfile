# syntax=docker/dockerfile:1.29@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Slim single-container image: Python + bash sandboxes under nsjail.
#   nsjail-build  compiles nsjail; only the binary leaves this stage
#   venv          builds /opt/venv (API) and /opt/sandbox-venv (sandbox code)
#   runtime       base image + nsjail runtime libs + venvs + app

ARG PYTHON_IMAGE=python:3.15-slim-trixie@sha256:0f67aa500f18586fe4e9bb124c4431661e28e5254fddab76027fc8b8fc751b8a

# ---------------------------------------------------------------- nsjail
FROM ${PYTHON_IMAGE} AS nsjail-build
ARG NSJAIL_REF=d86985bdfbf28669d56418ca09d99d994df70885
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential pkg-config git ca-certificates flex bison \
        protobuf-compiler libprotobuf-dev libnl-route-3-dev \
    && rm -rf /var/lib/apt/lists/*
RUN git clone https://github.com/google/nsjail.git /src/nsjail \
    && cd /src/nsjail \
    && git checkout "${NSJAIL_REF}" \
    && make -j"$(nproc)" \
    && strip nsjail

# ---------------------------------------------------------------- venvs
FROM ${PYTHON_IMAGE} AS venv
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_NO_CACHE_DIR=1
COPY requirements.txt /tmp/requirements.txt
COPY docker/requirements/sandbox.txt /tmp/sandbox.txt
# --only-binary: nothing compiles; a missing wheel fails the build loudly.
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --only-binary=:all: -r /tmp/requirements.txt \
    && /opt/venv/bin/pip uninstall -y pip \
    && python -m venv /opt/sandbox-venv \
    && /opt/sandbox-venv/bin/pip install --only-binary=:all: -r /tmp/sandbox.txt \
    && /opt/sandbox-venv/bin/pip uninstall -y pip \
    && find /opt/venv /opt/sandbox-venv -name '__pycache__' -prune -exec rm -rf {} +

# ---------------------------------------------------------------- runtime
FROM ${PYTHON_IMAGE} AS runtime

ARG VERSION=dev
ARG REVISION=unknown
LABEL org.opencontainers.image.title="librecodeinterpreter-slim" \
      org.opencontainers.image.description="Slim single-container code interpreter for LibreChat (Python and bash in nsjail)" \
      org.opencontainers.image.source="https://github.com/FlorianEndel/librecodeinterpreter-slim" \
      org.opencontainers.image.licenses="Apache-2.0" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}"

# Debian security updates the base image hasn't picked up yet, nsjail's
# runtime libraries and jq (bash tool calling); no compilers, no iptables.
RUN apt-get update && apt-get upgrade -y \
    && apt-get install -y --no-install-recommends \
        libprotobuf32t64 libnl-route-3-200 jq \
    && rm -rf /var/lib/apt/lists/* \
    # Nothing installs packages at runtime: remove pip from the base interpreter.
    && python -m pip uninstall -y pip \
    && rm -rf /root/.cache

COPY --from=nsjail-build /src/nsjail/nsjail /usr/local/bin/nsjail
COPY --from=venv /opt/venv /opt/venv
COPY --from=venv /opt/sandbox-venv /opt/sandbox-venv

# Sandbox layout and users (sandbox code runs as SANDBOX_UID, default 60001:
# a UID no host user has, since nsjail's process limit counts it host-wide).
RUN mkdir -p /var/lib/code-interpreter/sandboxes /var/lib/code-interpreter/empty_proc \
        /mnt/data /data /run/lock \
    && groupadd -g 60001 codeuser \
    && useradd -u 60001 -g codeuser -M -s /usr/sbin/nologin codeuser \
    && chown codeuser:codeuser /mnt/data \
    && chmod 0700 /data

WORKDIR /app
COPY --chmod=0755 docker/repl_server.py docker/ptc_server.py docker/ptc_bash_server.py /opt/
COPY src/ /app/src/

# Strip setuid/setgid bits so nothing in the sandbox can regain privileges.
RUN find / -xdev \( -perm -4000 -o -perm -2000 \) -type f -exec chmod u-s,g-s {} + 2>/dev/null || true

ENV PATH="/opt/venv/bin:${PATH}" \
    APP_VERSION=${VERSION} \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000
VOLUME ["/data"]
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5).status == 200 else 1)"]
CMD ["python", "-m", "src.main"]
