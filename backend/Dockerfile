FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/backend

WORKDIR /app

# System libraries required by OpenCV and Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Install CPU-only PyTorch first to keep image size manageable
RUN pip install --index-url https://download.pytorch.org/whl/cpu \
    torch torchvision

COPY backend/requirements.txt backend/requirements.docker.txt ./backend/
RUN pip install -r backend/requirements.docker.txt

COPY backend ./backend
COPY models ./models
RUN mkdir -p data/uploads data/interim data/processed

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port ${PORT:-8000}"]
