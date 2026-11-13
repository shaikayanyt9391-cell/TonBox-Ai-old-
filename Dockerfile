# Lightweight Python base image
FROM python:3.12-slim

# Prevent Python from writing .pyc files and enable immediate logging
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install FFmpeg and system utilities needed for audio conversion and video merging
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    curl \
    unzip \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Deno: JavaScript runtime that yt-dlp needs to solve YouTube challenges
RUN curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh

# Set working directory inside container
WORKDIR /app

# Copy requirements first to utilize Docker build layer caching
COPY requirements.txt .

# Install dependencies without local caching to save container space
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -U yt-dlp yt-dlp-ejs

# Copy all project files into the container
COPY . .

# Loading screen: put a splash into Streamlit's index.html (skips quietly if the layout changes)
RUN python patch_streamlit_index.py || true

# Expose default port
EXPOSE 8501

# Start Streamlit bound to 0.0.0.0 and dynamically bind Render's assigned $PORT
CMD ["sh", "-c", "python patch_streamlit_index.py || true; streamlit run app.py --server.port=${PORT:-8501} --server.address=0.0.0.0"]
