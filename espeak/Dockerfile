# Same base image as the official Piper app.
ARG BUILD_FROM=ghcr.io/home-assistant/base-debian:trixie-2026.11.1
FROM ${BUILD_FROM}

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

# eSpeak NG plus the Wyoming protocol library, installed into the system Python.
RUN \
    apt-get update \
    && apt-get install -y --no-install-recommends \
        espeak-ng \
        python3 \
        python3-pip \
    && rm -f /usr/lib/python3*/EXTERNALLY-MANAGED \
    && pip3 install --no-cache-dir "wyoming[zeroconf]>=1.5,<2" \
    && rm -rf /var/lib/apt/lists/*

COPY wyoming_espeak /usr/src/wyoming_espeak
ENV PYTHONPATH=/usr/src
COPY rootfs /
RUN chmod a+x /etc/s6-overlay/s6-rc.d/*/run

LABEL \
    org.opencontainers.image.title="Home Assistant App: eSpeak" \
    org.opencontainers.image.description="Text-to-speech with eSpeak NG" \
    org.opencontainers.image.source="https://github.com/codahq/wyoming-espeak" \
    org.opencontainers.image.licenses="MIT"
