---
icon: lucide/download
---

# Installation

Music Explorer runs as two Docker containers: the app, and [Redis](https://redis.io), which passes the loading job from the web pages to the background worker.

!!! warning
    The app container does not reach Redis with the configuration that is in the image, and then does not answer. Step 3 below works around that. See [Known Issues](../project/known-issues.md#deployment).

## 📦 Install with Docker Compose

1. Get the repository:

    ```bash
    git clone https://github.com/mark-me/music-explorer.git
    cd music-explorer
    ```

2. Make the folder that holds the database and your Discogs login:

    ```bash
    sudo mkdir -p /data/music-explorer
    ```

3. In `config/config.yml`, point both Redis addresses at the `redis` container:

    ```yaml
    celery_broker_url: 'redis://redis:6379/0'
    celery_result_backend: 'redis://redis:6379/0'
    ```

    Then add that file to the volumes of `music-explorer` in `docker-compose.yml`:

    ```yaml
        volumes:
          - /data/music-explorer:/data
          - ./config/config.yml:/app/config/config.yml:ro
    ```

4. Build the image, under the name that `docker-compose.yml` uses:

    ```bash
    docker build -t ghcr.io/mark-me/music_explorer:v0.0.1 .
    ```

5. Start the containers:

    ```bash
    docker compose up -d
    ```

6. Open `http://localhost:5000`. Without a database, the app opens its settings page.

## 💾 What is stored where {#storage}

Everything is in `/data/music-explorer` on the host.

| Path | Holds |
| ---- | ----- |
| `collection.db` | Your collection |
| `secrets.yml` | The access token for your Discogs account, as plain text |
| `backup/` | A copy of the database from before each load. Old copies are not removed. |
| `redis/` | The data of Redis |

!!! warning "Keep the app off the internet"
    The app has no login. Anyone who can open it can see your collection and start a load.
