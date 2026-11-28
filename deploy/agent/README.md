# DheeneX server agent

A small program that runs on each DheeneX server (VPS). It tells the Super Admin how the server is doing and carries
out deployments that the Super Admin starts from **Products & Plans → Deployments**.

- One file, `dheenex-agent.mjs`, Node.js 20 or newer, no npm packages.
- Runs as the systemd service `dheenex-agent`.
- Talks only to your DheeneX API, over HTTPS, with its own token.

## Install

1. In the admin go to **Products & Plans → Servers**, click **Add server** (or open a server → **Settings → Rotate
   token**). The token is shown **once**, together with the install command.
2. On the server, as root, run the command you were shown. It looks like this:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/<org>/<repo>/main/deploy/agent/install.sh \
     | sudo bash -s -- --api https://api.example.com --token dxa_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
   ```

   From a checkout of the repository the same works without curl:
   `sudo bash deploy/agent/install.sh --api https://api.example.com --token dxa_…`

   Other options: `--interval 30` (seconds between reports), `--compose-dir /opt/dheenex/deploy/compose` (where
   `compose.prod.yaml` and its `.env` are), `--token-file FILE` (keeps the token out of your shell history),
   `--source URL` (download the files from a mirror).

The installer copies the files to `/opt/dheenex-agent`, writes `/etc/dheenex-agent.env` (mode 0600, readable by root
only), installs and starts `dheenex-agent.service`, and sends a first report. The server shows as **Online** within a
minute.

The download address in the command comes from the API's `AGENT_INSTALL_URL` setting (default: this folder on GitHub)
and the `--api` address from `API_PUBLIC_URL` (or `https://api.<PLATFORM_DOMAIN>`).

Check it: `systemctl status dheenex-agent`, `journalctl -u dheenex-agent -f`.
Test without changing anything: `node /opt/dheenex-agent/dheenex-agent.mjs --once --dry-run` prints the report it
would send and the jobs waiting for it, and runs nothing.

## What it sends (every 30 seconds)

`POST /agent/report`: agent version, hostname, operating system, uptime, CPU %, memory (MB), disks from `df` (GB),
load average, network traffic (kbit/s), every Docker container (name, image, state, status, CPU %, memory, restart
count), the 10 busiest processes, and which colour (blue or green) is live. Nothing else: no files, no environment
variables, no logs except the output of deployment scripts it runs.

If Docker, `df` or `/proc` are missing, that part is simply left out.

The API keeps the latest report on the server and one data point per minute for the charts. A server that has not
reported for 3 minutes is shown as **Offline**.

## What it can do, and what it cannot

The agent asks `GET /agent/jobs` for work. A job is one of three fixed actions:

| Action   | Runs                                           | Arguments checked                                   |
|----------|------------------------------------------------|-----------------------------------------------------|
| DEPLOY   | `actions/deploy.sh <version> <colour> <strategy>` | version `^[A-Za-z0-9._-]{1,64}$`, colour BLUE or GREEN, strategy BLUE_GREEN, ROLLING or RECREATE |
| ROLLBACK | `actions/rollback.sh <colour>`                 | BLUE or GREEN                                       |
| RESTART  | `actions/restart.sh <service>`                 | server, admin or site                               |

- The API never sends commands, and the agent never runs text it receives: it runs one of these local scripts, with
  the arguments as separate values (no shell), only after checking them. Anything else is refused and reported as failed.
- The scripts' output streams back to the deployment page (the last 200 KB are kept).
- One job at a time; a job that runs longer than 30 minutes is stopped.
- The token only lets the agent report for its own server and take its own server's jobs. It cannot sign in to the
  admin or read anything else. Rotating the token in the admin cuts the old one off at once.
- The agent refuses to send its token over plain `http://` except to localhost (set `ALLOW_HTTP=1` in the config
  only on a private network).

It runs as root because the scripts drive Docker; review `actions/*.sh` before installing.

## Blue-green deployments

Each colour (`dheenex-blue`, `dheenex-green`) is its own compose project from `compose.bluegreen.yaml`: the server,
admin and site containers of one version, joined to the main stack's networks under names like `server-blue`.
Postgres, Redis, nginx/Caddy and backups stay in the main stack (`deploy/compose/compose.prod.yaml`).

`deploy.sh 1.5.0 GREEN BLUE_GREEN`:

1. `migrate check` with the new image: stops if the database schema does not match (apply the migration first, see
   `deploy/README.md`). Turn off with `MIGRATE_CHECK=0`.
2. Pulls the images and starts the GREEN stack next to the live BLUE one.
3. Waits until each container's health check passes, then calls the API's `/health` from inside it.
4. Switches the edge: writes the upstream file for GREEN into `/opt/dheenex-agent/state/proxy/` (atomic file swap)
   and reloads nginx (`nginx -t` first) or Caddy. If the reload fails, the old file is put back.
5. Records GREEN as live (`state/active-color`).
6. Stops BLUE's API at once, so scheduled jobs and queue workers never run twice. BLUE's admin and site keep running
   for `KEEP_OLD_MINUTES` (default 30), then stop. The containers are stopped, not removed.

If anything fails before step 4, BLUE keeps serving and nothing changes for customers. For a minute or two during
step 2-3 both APIs run; scheduled jobs that must never overlap should be guarded in the API itself.

**Rollback** (the Rollback button on a deployment): `rollback.sh BLUE` starts BLUE's stopped containers again, waits for
them to be healthy, switches the edge back and retires GREEN the same way. It works as long as the old colour's
containers exist; otherwise deploy the older version.

**ROLLING** updates server, admin, site of the target colour one after another; **RECREATE** recreates them at once.
Both run on the live colour (no switch).

### Edge set-up (once)

The edge must read the upstream file the agent writes. Two small changes in `deploy/compose`:

- **nginx** (`nginx/templates/dheenex.conf.template`): replace the three `upstream dheenex_…` lines with
  `include /etc/nginx/bluegreen/upstreams.conf;`
- **Caddy** (`caddy/Caddyfile`): after the `(proxy_headers)` snippet add `import /etc/caddy/bluegreen/upstreams.caddy`,
  and replace each `reverse_proxy server:5000 { import proxy_headers }` block with `import dheenex_api`
  (`admin:3000` → `import dheenex_admin`, `site:3100` → `import dheenex_site`).

Then start the edge with the extra file that mounts the folder:

```bash
cd /opt/dheenex/deploy/compose
docker compose -f compose.prod.yaml -f ../agent/compose.edge-bluegreen.yaml up -d --no-deps nginx   # or caddy
```

Until the first blue-green deploy the files point at the existing `server`, `admin`, `site` containers, so nothing
changes. The first blue-green deploy stops those (the single-colour app of project `dheenex`); from then on start the
main stack without them, e.g. `docker compose -f compose.prod.yaml -f ../agent/compose.edge-bluegreen.yaml up -d --no-deps postgres redis nginx backup`.

## Settings (`/etc/dheenex-agent.env`)

| Key                  | Default                          | Meaning                                              |
|----------------------|----------------------------------|------------------------------------------------------|
| API_URL              | (required)                       | DheeneX API address                                  |
| AGENT_TOKEN          | (required)                       | this server's token                                  |
| INTERVAL             | 30                               | seconds between reports (10-600)                     |
| DHEENEX_COMPOSE_DIR  | /opt/dheenex/deploy/compose      | folder with `compose.prod.yaml` and `.env`           |
| EDGE                 | auto                             | `nginx`, `caddy` or `none`                           |
| KEEP_OLD_MINUTES     | 30                               | how long the old colour's admin + site stay up (0 = stop now) |
| HEALTH_TIMEOUT       | 240                              | seconds to wait for a new stack to become healthy   |
| MIGRATE_CHECK        | 1                                | `0` skips the schema check before a deploy           |

The scripts read these keys one by one; the file is never executed. After editing: `systemctl restart dheenex-agent`.

## Update and uninstall

Update: run the install command again (the token and your extra settings are kept if you pass the same token).

Uninstall:

```bash
sudo bash /opt/dheenex-agent/install.sh --uninstall          # if you kept install.sh, or:
curl -fsSL <AGENT_INSTALL_URL>/install.sh | sudo bash -s -- --uninstall [--purge]
```

This stops and removes the service and the agent files. `--purge` also deletes `/etc/dheenex-agent.env` and the state
folder. Running app containers are not touched. Then delete the server (or rotate its token) in the admin.
