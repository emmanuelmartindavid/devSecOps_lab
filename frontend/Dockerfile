FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY index.html tsconfig.json vite.config.ts ./
COPY src ./src
RUN npm run build

FROM alpine:3.24
RUN apk upgrade --no-cache && apk add --no-cache 'nginx>=1.30.7-r0'
COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=build /app/dist /var/www/secureops
USER nginx
EXPOSE 8080
CMD ["nginx", "-g", "daemon off;"]
