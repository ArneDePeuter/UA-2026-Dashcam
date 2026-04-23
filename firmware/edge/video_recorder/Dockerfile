FROM python:3.11-bookworm

WORKDIR /app

ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    python3-pip \
    python3-gi \
    python3-gi-cairo \
    gir1.2-gstreamer-1.0 \
    gir1.2-gst-plugins-base-1.0 \
    gstreamer1.0-tools \
    gstreamer1.0-plugins-base \
    gstreamer1.0-plugins-good \
    gstreamer1.0-plugins-bad \
    gstreamer1.0-libav \
    ffmpeg \
    v4l-utils \
    && rm -rf /var/lib/apt/lists/*

RUN /usr/bin/python3 -m pip install --break-system-packages --no-cache-dir aiohttp aiomqtt

COPY video_recorder/main.py /app/
COPY resilient_uploader.py /app/

CMD ["/usr/bin/python3", "main.py"]
