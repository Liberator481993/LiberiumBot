# LiberiumBot

Production Telegram bot for the Liberium ecosystem. The bot is a standalone Python application using aiogram 3 and SQLite. GitHub Actions is used for source validation and optional VPS deployment; GitHub-hosted runners are **not** used to keep the live bot running.

## Features

- Russian and English interface, selected on first launch.
- Required subscription check for https://t.me/mm2hubscripts.
- Catalogs for Murder Mystery 2, Adopt Me, Blade Ball, Delta and Arceus X.
- Installation, launch and troubleshooting guides.
- SQLite storage for users and published materials.
- Telegram admin panel: add/update/delete catalog entries, publish channel posts, send broadcasts and view statistics.
- Admin access controlled by numeric Telegram user IDs in `ADMIN_IDS`.
- Startup verification of the Telegram token, required channel and administrator rights.
- Health heartbeat, SQLite integrity check, persistent data volume and verified database backups.
- Docker deployment with automatic restart after host or process restart.

The catalog is content-managed: the owner publishes actual files, links, versions and descriptions from the Telegram admin panel. No fake script files or demo content are inserted.

## Requirements

- Ubuntu/Debian VPS or another always-on Linux host.
- Docker Engine and the Docker Compose plugin.
- A Telegram bot token from https://t.me/BotFather.
- Your numeric Telegram user ID.
- The bot must be an administrator in the required channel. Grant it permission to publish posts if you plan to use the channel-post feature.

## Production installation

1. Clone the repository onto the VPS:

   ```bash
   git clone https://github.com/Liberator481993/LiberiumBot.git
   cd LiberiumBot
   ```

2. Create the production environment file:

   ```bash
   cp .env.example .env
   nano .env
   ```

3. Set at least `BOT_TOKEN` and `ADMIN_IDS`. Keep `CHANNEL_ID` and `CHANNEL_URL` pointed at the channel where the bot must check membership. Do not put the token into source code, GitHub commits, screenshots or chat messages.

4. Prepare writable persistent folders for the non-root container user, then start the service:

   ```bash
   sudo mkdir -p data backups
   sudo chown -R 10001:10001 data backups
   sudo chmod 700 data backups
   docker compose up -d --build
   docker compose ps
   docker compose logs -f --tail=100 liberium-bot
   ```

The service uses `restart: unless-stopped`. The SQLite database is stored in `./data` on the VPS, not inside the disposable container. Backups are stored in `./backups`. Rebuilding or replacing the container does not erase either directory.

On startup the bot validates its token, verifies that it can access the required channel and confirms that it is an administrator there. If a required setting or permission is missing, the process exits with a clear error instead of silently running a bot whose subscription gate cannot work.

## Configure the bot in Telegram

Open the bot and send `/start`. Select Russian or English, then subscribe to the required channel and tap “Check subscription”.

The owner opens `/admin`:

- **Manage content:** publish or update a catalog item with both language titles/descriptions, version, URL, optional document and optional image.
- **Create channel post:** prepare a text or image post, choose a button label/style, preview it and confirm publication.
- **Broadcast:** copy a message to registered users.
- **Statistics:** view the number of registered users and catalog entries.

The catalog starts empty until real content is published. This avoids presenting placeholder links or non-working downloads as live materials.

## Automatic production deployment

The repository includes a VPS deployment workflow. Configure these GitHub repository secrets:

| Secret | Value |
|---|---|
| `DEPLOY_HOST` | VPS hostname or IP |
| `DEPLOY_USER` | SSH deployment user |
| `DEPLOY_PORT` | SSH port; optional, defaults to 22 |
| `DEPLOY_PATH` | Absolute path of the cloned LiberiumBot repository |
| `DEPLOY_SSH_KEY` | Private SSH key for the deployment user |
| `DEPLOY_KNOWN_HOSTS` | Pinned SSH host-key line for the VPS |

The deployment user must be able to run Docker Compose. Clone the repository and create the server-side `.env` file before enabling automatic deployment. The bot token stays on the VPS and is not sent to GitHub Actions.

After these secrets are configured, each code push to `main` triggers:

1. SSH to the configured VPS using the pinned host key.
2. Fast-forward the repository to `origin/main`.
3. Rebuild and restart the persistent Docker service.
4. Display the Compose service status.

When the secrets are absent, the workflow explicitly skips deployment; it does not start a temporary polling bot on a GitHub runner.

## Database backups

Create and verify a backup manually:

```bash
docker compose exec -T liberium-bot python -m bot.backup
```

The backup tool uses SQLite's online backup API, verifies the resulting database, and keeps the newest 14 backups by default. To run it every day at 04:00 server time, add a cron entry (replace the path with the actual clone directory):

```cron
0 4 * * * cd /opt/LiberiumBot && docker compose exec -T liberium-bot python -m bot.backup >> /var/log/liberium-bot-backup.log 2>&1
```

Keep a second copy outside the VPS for disaster recovery. A backup stored only on the same disk does not protect against disk loss.

## Operations

- Status: `docker compose ps`
- Live logs: `docker compose logs -f --tail=100 liberium-bot`
- Restart: `docker compose restart liberium-bot`
- Update manually: `git pull --ff-only origin main && docker compose up -d --build`
- Stop: `docker compose down` (data and backups remain in their host directories)

Do not run two polling instances with the same bot token. The production Compose service is the single active polling instance.

## Development checks

GitHub Actions compiles the Python source and imports the application modules. Those checks do not start a Telegram polling session and do not replace a real launch on the configured VPS.
