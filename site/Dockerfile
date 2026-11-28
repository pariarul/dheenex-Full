# syntax=docker/dockerfile:1.7
#
# DheeneX One tenant website renderer (Next.js). Serves every organization's published CMS site on its subdomain
# and verified custom domains. Build from site/:
#   docker build --build-arg NEXT_PUBLIC_API_URL=https://api.dheenexone.com -t dheenex-site .
#
# NEXT_PUBLIC_API_URL is inlined into the browser bundle (contact form), so it is a build argument.
# API_URL (server-side reads, may be an internal address such as http://server:5000), SITE_REVALIDATE_SECRET,
# SITE_SCHEME and SITE_PORT are read at runtime.

ARG NODE_VERSION=22

FROM node:${NODE_VERSION}-bookworm-slim AS base
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 \
    NPM_CONFIG_UPDATE_NOTIFIER=false \
    NPM_CONFIG_FUND=false \
    NPM_CONFIG_AUDIT=false

FROM base AS deps
COPY package.json package-lock.json ./
RUN --mount=type=cache,target=/root/.npm npm ci

FROM base AS build
ARG NEXT_PUBLIC_API_URL=http://localhost:5000
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL} \
    NEXT_OUTPUT=standalone
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM base AS runtime
ENV NODE_ENV=production \
    PORT=3100 \
    HOSTNAME=0.0.0.0 \
    SITE_SCHEME=https
COPY --from=build --chown=node:node /app/.next/standalone ./
COPY --from=build --chown=node:node /app/.next/static ./.next/static
# ISR cache is written under .next at runtime
RUN mkdir -p .next/cache && chown -R node:node .next
USER node
EXPOSE 3100
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD node -e "fetch('http://127.0.0.1:'+(process.env.PORT||3100)+'/api/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["node", "server.js"]
