# Alpine base, as recommended for Home Assistant apps. Kept as small as possible:
# eSpeak NG, Python and the Wyoming library (pure Python, no dependencies). pip is
# only used to install it and removed again.
ARG BUILD_FROM=ghcr.io/home-assistant/base:3.23
FROM ${BUILD_FROM}

RUN \
    apk add --no-cache espeak-ng python3 \
    && apk add --no-cache --virtual .build py3-pip \
    && pip3 install --no-cache-dir --break-system-packages "wyoming>=1.5,<2" \
    && apk del .build

COPY wyoming_espeak /usr/src/wyoming_espeak
ENV PYTHONPATH=/usr/src \
    PYTHONDONTWRITEBYTECODE=1
COPY rootfs /
RUN chmod a+x /etc/s6-overlay/s6-rc.d/*/run

# Lets the Supervisor restart the app if the server stops accepting connections.
HEALTHCHECK --start-period=30s --interval=60s --timeout=5s --retries=3 \
    CMD python3 -c "import socket; socket.create_connection(('127.0.0.1', 10205), 3).close()" || exit 1

LABEL \
    org.opencontainers.image.title="Home Assistant App: eSpeak" \
    org.opencontainers.image.description="Text-to-speech with eSpeak NG" \
    org.opencontainers.image.source="https://github.com/codahq/wyoming-espeak" \
    org.opencontainers.image.licenses="MIT"
