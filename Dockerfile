FROM node:24-bookworm-slim AS web
WORKDIR /src
COPY package*.json ./
RUN npm ci --no-audit --no-fund
ARG APP
ENV APP=$APP
COPY vite.config.js tsconfig.json ./
COPY apps/$APP/ ./apps/$APP/
RUN npm run build

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 DB_PATH=/data/app.sqlite
WORKDIR /srv
COPY runtime.txt .
RUN pip install --no-cache-dir -r runtime.txt && useradd --uid 10001 --no-create-home app && mkdir /data && chown app /data
ARG APP
COPY apps/$APP/backend/ ./backend/
COPY --from=web /src/dist/$APP/ ./public/
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
