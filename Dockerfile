FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76 AS build
WORKDIR /src
COPY pyproject.toml constraints.txt ./
COPY duplex ./duplex
COPY studio ./studio
RUN python -m pip wheel --no-cache-dir --disable-pip-version-check --wheel-dir /wheels -c constraints.txt .

FROM python:3.12-slim@sha256:df5f432ededef71dda688441d1e57f631b2427541ac6cce5cf65da41745d3f76
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
COPY --from=build /wheels /wheels
RUN python -m pip install --no-cache-dir --disable-pip-version-check --no-index --find-links=/wheels subactor-duplex==0.11.0 \
 && python -m pip check \
 && mkdir -p /state /app && chown 10001:10001 /state
WORKDIR /app
COPY registry ./registry
COPY samples/faktury ./samples/faktury
USER 10001:10001
RUN python -m studio check > /dev/null
EXPOSE 8045
ENTRYPOINT ["python","-m","studio"]
CMD ["serve","--container","--state","/state","--port","8045"]
