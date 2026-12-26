FROM node:22-bookworm-slim AS build
WORKDIR /web
RUN npm install --global pnpm@9.12.0
COPY . .
ENV VITE_API_URL=""
RUN pnpm install --frozen-lockfile && pnpm --filter @platform/web build

FROM nginx:stable-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/apps/web/dist/ /usr/share/nginx/html/
EXPOSE 8080
