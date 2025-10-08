FROM ubuntu:22.04

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.11 \
    python3-pip \
    ffmpeg \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application files
COPY restreamer_ai.py .
COPY stream_processor.py .
COPY audio_mixer.py .

# Make scripts executable
RUN chmod +x restreamer_ai.py

# Expose ports
EXPOSE 1935 1936 5000

# Environment variables with defaults
ENV INPUT_RTMP_URL=rtmp://localhost:1935/live/input
ENV OUTPUT_RTMP_URL=rtmp://localhost:1936/live/output
ENV FRAME_INTERVAL=5
ENV COMMENTARY_STYLE=casual
ENV VISION_MODEL=gemini-2.5-flash
ENV TTS_VOICE=nova

# Run the application
CMD ["python3", "restreamer_ai.py"]
