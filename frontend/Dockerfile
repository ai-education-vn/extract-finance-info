# Multi-stage build for Next.js (app dir)
FROM node:18-alpine AS builder
WORKDIR /app

# Install OS deps for sharp (optional) and build tools
RUN apk add --no-cache libc6-compat python3 make g++ build-base

# Copy package files and install
COPY package.json package-lock.json* ./ 
# if you use pnpm/yarn, adjust accordingly
RUN npm ci --production=false

# Copy source and build
COPY . .
ENV NEXT_TELEMETRY_DISABLED 1
RUN npm run build

# Production image
FROM node:18-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
# Create non-root user
RUN addgroup -S next && adduser -S next -G next
# Copy built files + package.json for start
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public
COPY --from=builder /app/package.json ./package.json
COPY --from=builder /app/node_modules ./node_modules

# Set env defaults (override in compose)
ENV PORT=3000
EXPOSE 3000

USER next
CMD ["npm", "run", "start"]