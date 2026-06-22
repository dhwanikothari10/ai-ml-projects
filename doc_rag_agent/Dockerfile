FROM python:3.13-slim

WORKDIR /app

# Work around a known issue with Hugging Face Spaces' current base image:
# the Debian Trixie package index it ships with sometimes can't locate
# packages like tesseract-ocr even though they exist in Debian's live repos.
# Forcing a fresh apt-get update against the standard mirror before installing
# resolves this in the cases reported by other Spaces hitting the same bug.
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    poppler-utils \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8501

HEALTHCHECK CMD curl --fail http://localhost:8501/_stcore/health

ENTRYPOINT ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
