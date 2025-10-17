# Multi-stage build for Next.js (app dir)
FROM node:18-alpine AS builder
WORKDIR /app

# build-time args -> dùng khi chạy `docker build --build-arg ...`
ARG NEXT_PUBLIC_API_URL
ARG NEXT_PUBLIC_WS_URL

# Đặt mặc định nếu không truyền arg
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL:-http://localhost:8000}
ENV NEXT_PUBLIC_WS_URL=${NEXT_PUBLIC_WS_URL:-ws://localhost:8000/ws}

# Install OS deps
RUN apk add --no-cache libc6-compat python3 make g++ build-base

# Copy package files and install
COPY package.json package-lock.json* ./ 
# if you use pnpm/yarn, adjust accordingly
RUN npm ci --production=false

# Copy source and build (Next will inline NEXT_PUBLIC_* vào bundle)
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
RUN mkdir -p .next/cache && chown -R next:next .next
ENV PORT=3000
EXPOSE 3000
USER next
CMD ["npx", "next", "start", "-H", "0.0.0.0", "-p", "3000"]