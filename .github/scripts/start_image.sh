#!/bin/bash
# Starts an image with Redis next to it, and waits until the web app answers, with its help, and the
# worker is ready. Both wait for Redis, so both show that they reach it. Then opens its pages with a
# small collection, as the tests do not run on the image.
#
# Usage: start_image.sh <image>
set -euo pipefail

docker network create check
docker run --detach --name redis --network check redis:8.0-M03-alpine3.21
docker run --detach --name app --network check --publish 5000:5000 \
  --env REDIS_URL=redis://redis:6379/0 "$1"
for _ in $(seq 60); do
  if curl --silent --fail --output /dev/null http://localhost:5000/config \
    && curl --silent --fail http://localhost:5000/help/user/ | grep "Groove Atlas · version" > /dev/null \
    && docker logs app 2>&1 | grep "celery@.* ready" > /dev/null; then
    echo "The web app answers, it has its help, and the worker is ready"
    docker exec --interactive app python - < "$(dirname "$0")/open_pages.py" || { docker logs app; exit 1; }
    exit 0
  fi
  sleep 1
done
docker logs app
exit 1
