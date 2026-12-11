FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TF_CPP_MIN_LOG_LEVEL=2 \
    PIP_NO_CACHE_DIR=1

# OpenCV (pulled in by Ultralytics/DeepFace) needs these at runtime.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install -r requirements.txt gunicorn==21.2.0

COPY . .

# SQLite database and uploaded photos live here; mount these in production.
RUN mkdir -p instance uploads

EXPOSE 5000

# One worker on purpose: every extra worker loads its own YOLO/FaceNet copy.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "300", "app:create_app()"]
