FROM python:3.13-slim

ENV PIP_NO_CACHE_DIR=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV M1_RL_ENVS_TEMPLATE_REV=v2-public

USER root

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        curl \
        ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && curl -LsSf https://astral.sh/uv/install.sh | UV_INSTALL_DIR=/usr/local/bin sh \
 && chmod 755 /usr/local/bin/uv /usr/local/bin/uvx

ENV UV_PYTHON_INSTALL_DIR=/opt/uv-python

RUN mkdir -p /opt/uv-python /opt/uv-cache \
 && uv python install --install-dir /opt/uv-python 3.13 \
 && chmod -R a+rX /opt/uv-python /opt/uv-cache

ENV UV_CACHE_DIR=/opt/uv-cache \
    UV_TOOL_DIR=/opt/uv-tools \
    UV_TOOL_BIN_DIR=/opt/uv-tools/bin \
    UV_PYTHON=3.13 \
    UV_PYTHON_PREFERENCE=only-managed

RUN id -u user >/dev/null 2>&1 || useradd -m -u 1000 -s /bin/bash user \
 && mkdir -p /opt/uv-tools/bin \
 && chown -R user:user /opt/uv-cache /opt/uv-tools

RUN apt-get update \
 && apt-get install -y --no-install-recommends git bash \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /repo

COPY requirements.txt /repo/requirements.txt
RUN pip install -r /repo/requirements.txt


COPY app/ /repo/app/
COPY tests/ /repo/tests/
COPY pytest.ini /repo/pytest.ini


ENV GIT_AUTHOR_NAME=build GIT_AUTHOR_EMAIL=build@aspen.local \
    GIT_COMMITTER_NAME=build GIT_COMMITTER_EMAIL=build@aspen.local \
    GIT_AUTHOR_DATE="" \
    GIT_COMMITTER_DATE=""

RUN git init -q \
 && git add -A \
 && git config --global --add safe.directory /repo \
 && git commit -q -m "buggy starter (download manifest gap v1)" \
 && (git remote remove origin 2>/dev/null || true)

RUN chown -R user:user /repo \
 && mkdir -p /logs/verifier /logs/artifacts /installed-agent \
 && chown -R user:user /logs /installed-agent

ENV PYTHONPATH=/repo

CMD ["sleep", "infinity"]