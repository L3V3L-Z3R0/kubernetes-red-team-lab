FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    REPORT_PDF_FONT=/usr/share/fonts/truetype/nanum/NanumGothic.ttf

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-nanum \
    && test -r "$REPORT_PDF_FONT" \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py ./
COPY templates/ ./templates/
COPY static/ ./static/
COPY sample_reports/ ./sample_reports/

RUN mkdir -p generated/pdf generated/zip \
    && chown -R 10001:10001 generated

USER 10001:10001

EXPOSE 5000

CMD ["python", "app.py"]
