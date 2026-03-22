FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y netcat-traditional

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN echo '#!/bin/sh\n\
while ! nc -z $DB_HOST 5432; do\n\
  echo "Waiting for postgres..."\n\
  sleep 1\n\
done\n\
echo "PostgreSQL started"\n\
python manage.py migrate --noinput\n\
python manage.py runserver 0.0.0.0:8000' > /app/start.sh && chmod +x /app/start.sh

CMD ["/app/start.sh"]
