FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
    poppler-utils libreoffice-writer fontconfig fonts-liberation ca-certificates \
    && apt-get clean
ARG REQUIREMENTS=dev.txt
COPY requirements/ requirements/
RUN pip install --no-cache-dir -r "requirements/$REQUIREMENTS" && pip check
RUN pdftotext -v && libreoffice --headless --version
RUN useradd --create-home --uid 10001 asmep && mkdir -p /app/media && chown asmep /app/media
COPY . .
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "-b", "0.0.0.0:8000", "-w", "3"]
