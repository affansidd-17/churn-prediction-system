FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ml ml
COPY backend backend
RUN useradd app && mkdir -p ml/artifacts && chown app ml/artifacts
USER app
WORKDIR /app/backend
CMD ["sh", "-c", "python manage.py migrate && python manage.py train --if-missing && python manage.py seed && gunicorn config.wsgi -b 0.0.0.0:8000 -w 2"]
