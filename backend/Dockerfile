FROM python:3.11-slim

WORKDIR /app

# System deps for faiss
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    && rm -rf /var/lib/apt/lists/*

# Install deps
COPY pyproject.toml /app/
COPY requirements.txt /app/

RUN pip install -U pip \
    && pip install -r requirements.txt

# Copy app
COPY . /app

EXPOSE 8000

CMD ["bash", "-lc", "uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload"]
