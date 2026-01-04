"""
Advanced deployment and testing utilities for G.O.A.T system.
Includes Docker configuration, CI/CD support, and production deployment.
"""

# ============================================================================
# DOCKERFILE - Docker containerization for deployment
# ============================================================================

dockerfile_content = """
# Use Python 3.11 slim image
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    build-essential \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create directories
RUN mkdir -p logs results cache

# Expose Streamlit port
EXPOSE 8501

# Healthcheck
HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health || exit 1

# Default command - run Streamlit
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
"""

# ============================================================================
# DOCKER-COMPOSE - Multi-container orchestration
# ============================================================================

docker_compose_content = """
version: '3.8'

services:
  research-agent:
    build: .
    ports:
      - "8501:8501"
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      - PYTHONUNBUFFERED=1
      - LOG_LEVEL=INFO
    volumes:
      - ./logs:/app/logs
      - ./results:/app/results
      - ./cache:/app/cache
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8501/_stcore/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  # Optional: Redis for caching (future enhancement)
  # redis:
  #   image: redis:7-alpine
  #   ports:
  #     - "6379:6379"
  #   volumes:
  #     - redis_data:/data
  #
  # volumes:
  #   redis_data:
"""

# ============================================================================
# GITHUB ACTIONS - CI/CD Pipeline
# ============================================================================

github_actions_content = """
name: G.O.A.T CI/CD Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.9', '3.10', '3.11']
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-cov pylint black
    
    - name: Lint with pylint
      run: |
        pylint src/ utils/ config/ --disable=C0103,R0913,R0914
      continue-on-error: true
    
    - name: Format check with black
      run: |
        black --check src/ utils/ config/
      continue-on-error: true
    
    - name: Run tests
      run: |
        pytest tests/ -v --cov=src --cov-report=xml
      continue-on-error: true
    
    - name: Verify imports and syntax
      run: |
        python verify.py

  build-docker:
    runs-on: ubuntu-latest
    if: github.event_name == 'push' && github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Build Docker image
      run: |
        docker build -t goat-research:latest .
      continue-on-error: true
"""

# ============================================================================
# PYTEST CONFIGURATION - Unit and integration tests
# ============================================================================

pytest_config = """
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = -v --tb=short

[coverage:run]
source = src, utils, config
omit = 
    */tests/*
    */test_*.py
    */__init__.py
"""

# ============================================================================
# Deployment Notes
# ============================================================================

deployment_guide = """
# G.O.A.T Deployment Guide

## Local Development
1. Clone repository
2. Run: pip install -r requirements.txt
3. Set GOOGLE_API_KEY in .env
4. Run: streamlit run app.py

## Docker Deployment
1. Build image: docker build -t goat-research:latest .
2. Run container:
   docker run -e GOOGLE_API_KEY=your_key -p 8501:8501 goat-research:latest

## Docker Compose (Recommended)
1. Set GOOGLE_API_KEY in .env
2. Run: docker-compose up -d
3. Access at http://localhost:8501

## Cloud Deployment (Google Cloud)
1. Create Cloud Run service
2. Set environment variable: GOOGLE_API_KEY
3. Deploy: gcloud run deploy goat-research --image gcr.io/project/goat-research

## Production Considerations
- Use environment variables for all secrets
- Enable SSL/TLS for HTTPS
- Set up monitoring and logging
- Configure rate limiting on API calls
- Use Redis for caching (future enhancement)
- Set up auto-scaling for concurrent requests
- Monitor memory usage (set limits)
"""

print("Deployment configuration templates generated")
print("\nTo use Docker deployment:")
print("1. Save dockerfile_content to: Dockerfile")
print("2. Save docker_compose_content to: docker-compose.yml")
print("3. Run: docker-compose up -d")
