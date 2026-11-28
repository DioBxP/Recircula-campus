# Imagen de ReCircula Campus: mismo entorno en la laptop, en el CI y en cualquier nube.
FROM python:3.12-slim

ARG VERSION=dev
ARG COMMIT=local
LABEL org.opencontainers.image.title="ReCircula Campus" \
      org.opencontainers.image.description="Préstamo y reparación de tecnología estudiantil (IS-505)" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${COMMIT}"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8000 \
    RECIRCULA_DB=/datos/recircula.db \
    RECIRCULA_VERSION=${VERSION} \
    RECIRCULA_COMMIT=${COMMIT}

WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Usuario sin privilegios y carpeta de datos persistente
RUN useradd --create-home --uid 10001 recircula && mkdir /datos && chown recircula /datos
USER recircula
VOLUME ["/datos"]
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request,os; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/salud', timeout=2)"

# El token de operación NO va en la imagen: se pasa al ejecutar (-e o --env-file).
CMD ["python", "-m", "app"]
