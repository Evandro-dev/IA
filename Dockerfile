FROM node:26.15.1-trixie-slim AS web
WORKDIR /web
RUN npm install --global npm@12.2.3 --no-fund --no-audit
COPY frontend/package*.json ./
RUN npm ci --no-fund --no-audit
COPY frontend/ ./
RUN npm run build

FROM python:3.15.3-slim-trixie AS dependencies
WORKDIR /build
COPY backend/requirements.txt .
RUN python -m venv /opt/venv \
 && /opt/venv/bin/python -m pip install --no-cache-dir pip==26.3.1 \
 && /opt/venv/bin/python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt

FROM python:3.15.3-slim-trixie AS runtime

ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv/backend
COPY --from=dependencies /opt/venv /opt/venv

# Remove package installation tools from the runtime image.
RUN /opt/venv/bin/python -m pip uninstall -y pip \
 && /usr/local/bin/python -m pip uninstall -y pip \
 && rm -rf /usr/local/lib/python3.15/ensurepip
RUN groupadd -g 10001 ia && useradd --no-create-home --uid 10001 --gid ia ia \
 && mkdir -p data/policy data/objects && chown ia:ia data/policy data/objects && chmod 700 data/objects
COPY backend/app app
COPY backend/migrations migrations
COPY backend/alembic.ini .
USER 10001:10001
CMD ["python","-m","app.entrypoints.worker"]

FROM runtime AS api
COPY --from=web /web/dist /srv/frontend/dist
EXPOSE 8000
CMD ["uvicorn","app.entrypoints.main:app","--host","0.0.0.0","--port","8000","--no-access-log","--no-proxy-headers","--timeout-graceful-shutdown","25"]
