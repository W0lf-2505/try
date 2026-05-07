FROM debian:bookworm-slim

# Install required packages including LibreOffice and dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 \
    python3-pip \
    python3-venv \
    libreoffice \
    libreoffice-writer \
    fonts-dejavu \
    curl \
    ca-certificates \
    lsb-release \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for security
RUN useradd -m -s /bin/bash appuser

# Set working directory
WORKDIR /src

# Create virtual environment
RUN python3 -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements first for better caching
COPY app/requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app

# Only chown persistent directories — /tmp is handled at runtime
RUN chown -R appuser:appuser /src

# Tell LibreOffice to use a writable profile directory
ENV HOME=/home/appuser
ENV USERPROFILE=/home/appuser

# Switch to non-root user
USER appuser

# Create temp dirs at runtime (persists correctly unlike build-time /tmp)
CMD ["sh", "-c", "mkdir -p /tmp/docx2pdf/uploads /tmp/docx2pdf/output /tmp/lo_profile && \
    uvicorn app.main:app --host 0.0.0.0 --port 8000"]