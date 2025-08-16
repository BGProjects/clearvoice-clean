# RunPod Serverless Dockerfile for ClearVoiceSilence
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies including FFmpeg
RUN apt-get update && apt-get install -y \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all source code
COPY main.py .
COPY specialized_audio_processor.py .
COPY runpod_handler.py .
COPY modules/ ./modules/

# Set Python path
ENV PYTHONPATH=/app

# Command to run the serverless handler
CMD ["python", "-u", "runpod_handler.py"]