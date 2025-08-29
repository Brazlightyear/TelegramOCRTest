FROM python:3.11-slim

# System deps: Tesseract (pt+en) + OpenCV runtime
RUN apt-get update && apt-get install -y \
    tesseract-ocr \
    tesseract-ocr-por \
    tesseract-ocr-eng \
    libtesseract-dev \
    libgl1 \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements first for layer caching
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt \ 
    && pip install --no-cache-dir opencv-python-headless rapidfuzz

# Copy application code
COPY . /app

# Ensure src is a package and run as module
ENV PYTHONUNBUFFERED=1
# Not strictly needed when running as module, but helps other tooling
ENV PYTHONPATH=/app

# Default command runs the package entrypoint
CMD ["python", "-m", "src.main"]
