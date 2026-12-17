# Multi-stage Dockerfile for a Python application

# ================================
# Stage 0: Frontend build
# Builds the React/Vite SPA so it can be served by the FastAPI app.
# ================================
FROM node:22-alpine AS frontend
WORKDIR /frontend

# Install deps from lockfile first for better layer caching
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

# Build the production bundle into /frontend/dist
COPY frontend/ ./
RUN npm run build

# ================================
# Stage 1: Dependencies
# ================================
FROM python:3.11-slim AS deps
WORKDIR /app

# Copy dependency and build files
COPY config/requirements.txt ./
COPY pyproject.toml ./
COPY src/ ./src/

# Install package with dependencies
RUN pip install --no-cache-dir .

# ================================
# Stage 2: Builder (Optional - if any build steps are needed)
# If no build steps are needed, you can skip this stage and copy directly from 'deps' to 'runner'
# ================================
# FROM python:3.11-slim AS builder
# WORKDIR /app
#
# # Copy source code
# COPY . .
#
# # Any build steps here, e.g., compiling protobufs, etc.
# # RUN python setup.py build

# ================================
# Stage 3: Runner
# ================================
FROM python:3.11-slim AS runner
WORKDIR /app

# Create non-root user for security
RUN addgroup --system appuser && adduser --system --uid 1001 appuser

# Copy installed Python packages from deps stage
COPY --from=deps /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=deps /usr/local/bin /usr/local/bin

# Copy application code
COPY . .

# Copy the built SPA from the frontend stage and point the app at it
COPY --from=frontend /frontend/dist /app/frontend/dist
ENV KRYPTOS_FRONTEND_DIST=/app/frontend/dist

# Change ownership to non-root user
RUN chown -R appuser:appuser /app

# Install dev requirements for test execution
RUN pip install --no-cache-dir -r config/requirements-dev.txt

# Point HuggingFace cache at /tmp so appuser can write without a home dir
ENV HF_HOME=/tmp/hf_cache

# Switch to non-root user
USER appuser

# Health check (Example - adjust based on your application's health endpoint)
# HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
#   CMD curl --fail http://localhost:5000/health || exit 1 # TODO: Adjust health check URL

# Start the application (serve subcommand runs the FastAPI server)
# Bind to loopback inside the container; the host publishes the port on loopback via docker-compose.
# This prevents accidental exposure if the container is run with -p 8000:8000 without explicit 127.0.0.1.
CMD ["python", "-m", "kryptos.cli.main", "serve", "--host", "127.0.0.1"]
