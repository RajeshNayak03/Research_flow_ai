# Next.js frontend. Build from the repo root: docker build -f frontend/Dockerfile .
FROM node:22-slim
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ .
# next.config.ts proxies /api/* to this address; rewrites are fixed at build time, so it is a build arg.
ARG API_URL=http://backend:8000
ENV API_URL=${API_URL} NEXT_TELEMETRY_DISABLED=1
RUN npm run build && npm prune --omit=dev && chown -R node:node .next
USER node
EXPOSE 3000
CMD ["npm", "start"]
