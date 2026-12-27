#!/bin/bash
# Starts an image with Redis next to it, and waits until the web app answers and the worker is
# ready. Both wait for Redis, so both show that they reach it.
#
# Usage: start_image.sh <image>
set -euo pipefail

docker network create check
docker run --detach --name redis --network check redis:8.0-M03-alpine3.21
docker run --detach --name app --network check --publish 5000:5000 \
  --env REDIS_URL=redis://redis:6379/0 "$1"
for _ in $(seq 60); do
  if curl --silent --fail --output /dev/null http://localhost:5000/config \
    && docker logs app 2>&1 | grep "celery@.* ready" > /dev/null; then
    echo "The web app answers and the worker is ready"
    exit 0
  fi
  sleep 1
done
docker logs app
exit 1
