FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    chromium xvfb x11vnc novnc websockify fonts-dejavu-core x11-utils xauth \
    && test -f /usr/share/novnc/vnc.html \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip install --no-cache-dir playwright==1.51.0 \
    && useradd --uid 10002 --no-create-home --shell /usr/sbin/nologin labuser
WORKDIR /opt/duplex
COPY desktop.py media_test.py .
USER 10002:10002
ENTRYPOINT ["python","desktop.py"]
