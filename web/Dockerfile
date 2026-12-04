FROM node:22.21.1-alpine AS build
WORKDIR /web
ARG VITE_DATOS_DEMO=false
ENV VITE_DATOS_DEMO=$VITE_DATOS_DEMO
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.28.0-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /web/dist /usr/share/nginx/html
