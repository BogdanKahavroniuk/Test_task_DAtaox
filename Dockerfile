FROM mcr.microsoft.com/playwright/python:v1.49.1-jammy

WORKDIR /app


ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=Europe/Kyiv

RUN apt-get update && apt-get install -y --no-install-recommends \
    tzdata \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
RUN mkdir -p /app/dumps

CMD ["python", "-m", "app.main"]