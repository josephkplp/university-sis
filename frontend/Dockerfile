# Web app image: the built React app served by nginx. Runs on its own:
#   docker run -p 8080:80 -e API_URL=https://api.example.com/api sis-web
# or behind the reverse proxy of one of the compose bundles in ../deploy.
# Settings are read at start-up (docker/40-sis-config.sh), so one image serves
# every university and both deployment modes.
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY docker/40-sis-config.sh /docker-entrypoint.d/40-sis-config.sh
COPY --from=build /app/dist /usr/share/nginx/html
RUN chmod +x /docker-entrypoint.d/40-sis-config.sh
# Defaults: the web app and the API share one address (the reverse proxy sends /api to the API).
ENV API_URL=/api \
    TENANT_MODE=domain \
    DEFAULT_UNIVERSITY= \
    GOOGLE_CLIENT_ID= \
    PAYMENTS_SANDBOX=0
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1/config.js >/dev/null || exit 1
