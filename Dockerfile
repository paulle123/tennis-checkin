# Same Python version as local development.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Requirements first: Docker reuses this layer when only the code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Only the app itself, so a stray database or roster can't end up in the image.
COPY app ./app

# Run as a normal user. /data is where the persistent volume is mounted.
RUN useradd --create-home appuser && mkdir -p /data && chown appuser /data
USER appuser
ENV DATABASE_PATH=/data/checkin.db

EXPOSE 8000

# init-db only creates missing tables, so it is safe on every boot. It runs here
# and not in a Fly release_command, which has no access to the volume.
# "exec" lets gunicorn receive the stop signal and finish open requests.
CMD ["sh", "-c", "flask --app app init-db && exec gunicorn --bind 0.0.0.0:8000 --workers 2 'app:create_app()'"]
