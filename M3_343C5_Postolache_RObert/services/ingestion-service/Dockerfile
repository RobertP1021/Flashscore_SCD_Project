FROM python:3.11-slim

WORKDIR /app

# Instaleaza netcat pentru asteptarea PostgreSQL
RUN apt-get update && \
    apt-get install -y netcat-traditional && \
    rm -rf /var/lib/apt/lists/*

# Copiaza si instaleaza dependinte Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiaza codul aplicatiei
COPY . .

# Creeaza script startup cu asteptare PostgreSQL
RUN echo '#!/bin/sh\n\
while ! nc -z $DB_HOST 5432; do\n\
  echo "Waiting for postgres..."\n\
  sleep 1\n\
done\n\
echo "PostgreSQL started"\n\
python manage.py migrate --noinput\n\
python manage.py runserver 0.0.0.0:8000' > /app/start.sh && chmod +x /app/start.sh

CMD ["/app/start.sh"]
