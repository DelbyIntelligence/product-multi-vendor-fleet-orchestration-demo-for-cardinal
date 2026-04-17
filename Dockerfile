# Multi-stage Docker build for Delby Dexterity

# ============================================================================
# Stage 1: Python ML Backend
# ============================================================================
FROM python:3.10-slim as python-backend

WORKDIR /app/python

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Python requirements and install
COPY python/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Python source code
COPY python/ .

# Pre-download a trained model or train a small one (optional)
# RUN python train.py --epochs 5 --train-samples 1000 --val-samples 200

EXPOSE 8000

CMD ["python", "inference.py", "--host", "0.0.0.0", "--port", "8000"]


# ============================================================================
# Stage 2: Node.js Frontend Build
# ============================================================================
FROM node:20-alpine as frontend-build

WORKDIR /app/frontend

# Copy package files
COPY product-110196/package*.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY product-110196/ .

# Build for production
RUN npm run build

# ============================================================================
# Stage 3: Production - Nginx + Python
# ============================================================================
FROM python:3.10-slim as production

WORKDIR /app

# Install nginx and supervisor for running multiple services
RUN apt-get update && apt-get install -y \
    nginx \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY python/requirements.txt /app/python/
RUN pip install --no-cache-dir -r /app/python/requirements.txt

# Copy Python backend
COPY python/ /app/python/

# Copy built frontend from previous stage
COPY --from=frontend-build /app/frontend/dist /usr/share/nginx/html

# Copy nginx configuration
COPY docker/nginx.conf /etc/nginx/nginx.conf

# Copy supervisor configuration
COPY docker/supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# Expose ports
EXPOSE 80 8000

# Start supervisor (manages nginx + python server)
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/conf.d/supervisord.conf"]
