# Build context = repository root (see docker-compose.yml)
FROM node:20-alpine AS build
WORKDIR /app
COPY frontend/classic-room/package.json frontend/classic-room/package-lock.json ./
RUN npm ci
COPY frontend/classic-room/ ./
ENV VITE_SAME_ORIGIN=true
# 1) the original room (served at /classic/)   2) the landing + details pages (served at /)
RUN VITE_BASE=/classic/ npx vite build && \
    npx vite build --config vite.start.config.js && \
    mv dist-start/start.html dist-start/index.html

FROM nginx:1.27-alpine
COPY gateway/nginx-main.conf /etc/nginx/nginx.conf
COPY gateway/conf.d/ /etc/nginx/conf.d/
COPY --from=build /app/dist-start/ /usr/share/nginx/html/
COPY --from=build /app/dist/ /usr/share/nginx/html/classic/
# Ava's page is static: nginx serves it directly (fast, cached), only her API calls reach the Ava server
COPY frontend/ava-ui/index.html frontend/ava-ui/app.js /usr/share/nginx/html/interview/
HEALTHCHECK --interval=15s --timeout=4s --retries=5 CMD wget -qO- http://127.0.0.1/healthz >/dev/null 2>&1 || exit 1
