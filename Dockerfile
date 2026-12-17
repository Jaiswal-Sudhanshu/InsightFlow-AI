FROM node:24-bookworm-slim AS frontend-build
WORKDIR /build
ENV NEXT_TELEMETRY_DISABLED=1
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim-bookworm AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 NEXT_TELEMETRY_DISABLED=1
WORKDIR /app
COPY --from=frontend-build /usr/local/bin/node /usr/local/bin/node
COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt \
    && useradd --system --create-home app
COPY backend/ ./backend/
COPY --from=frontend-build --chown=app:app /build/.next/standalone ./frontend/
COPY --from=frontend-build --chown=app:app /build/.next/static ./frontend/.next/static
COPY deploy/start.sh ./start.sh
USER app
CMD ["bash", "/app/start.sh"]
