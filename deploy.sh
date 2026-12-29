#!/bin/bash
set -e
cd /var/www/rundballen25
COMPOSE="docker-compose -f docker-compose.prod.yml"

echo "==> Pulling latest code..."
git pull
echo "==> Building image..."
$COMPOSE build web
echo "==> Removing old web container..."
docker rm -f rundballen25_web_1 2>/dev/null || true
echo "==> Starting containers..."
$COMPOSE up -d

# Der Container führt beim Start migrate und collectstatic aus.
# Sobald er auf Port 8001 antwortet, ist beides fertig.
echo "==> Waiting for app..."
for i in $(seq 1 60); do
  curl -s -o /dev/null http://127.0.0.1:8001/ && break
  if [ "$i" = 60 ]; then
    echo "App antwortet nicht:"
    docker logs --tail 40 rundballen25_web_1
    exit 1
  fi
  sleep 2
done

# nginx liest /static/ aus diesem Ordner, nicht aus dem Container
echo "==> Copying static files for nginx..."
docker cp rundballen25_web_1:/app/staticfiles/. /var/www/rundballen25/staticfiles/

echo "==> Done."
