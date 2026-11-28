#!/usr/bin/env bash
# Installs (or updates) the DheeneX agent as a systemd service. Run as root:
#
#   curl -fsSL <AGENT_INSTALL_URL>/install.sh | sudo bash -s -- --api https://api.example.com --token dxa_…
#
# or from a checkout:  sudo bash deploy/agent/install.sh --api https://api.example.com --token dxa_…
#
# Options:
#   --api URL            DheeneX API address (https)                                   required
#   --token TOKEN        agent token from Super Admin → Servers (shown once)            required (or --token-file)
#   --token-file FILE    read the token from a file instead of the command line
#   --interval SECONDS   report every N seconds                                          [30]
#   --compose-dir DIR    deploy/compose of the DheeneX checkout on this server           [/opt/dheenex/deploy/compose]
#   --source URL         where to download the agent files when not run from a checkout [$DHEENEX_AGENT_SOURCE]
#   --uninstall          stop and remove the agent (keeps /etc/dheenex-agent.env unless --purge)
set -Eeuo pipefail

INSTALL_DIR=/opt/dheenex-agent
CONFIG=/etc/dheenex-agent.env
UNIT=/etc/systemd/system/dheenex-agent.service
SOURCE="${DHEENEX_AGENT_SOURCE:-https://raw.githubusercontent.com/your-org/dheenex-one/main/deploy/agent}"
API="" TOKEN="" TOKEN_FILE="" INTERVAL=30 COMPOSE_DIR=/opt/dheenex/deploy/compose UNINSTALL=0 PURGE=0
FILES=(dheenex-agent.mjs install.sh compose.bluegreen.yaml compose.edge-bluegreen.yaml README.md actions/lib.sh actions/deploy.sh actions/rollback.sh actions/restart.sh actions/stop-idle.sh)

say() { printf '\033[1m==>\033[0m %s\n' "$*"; }
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }

while [[ $# -gt 0 ]]; do
  case "$1" in
    --api) API="${2:-}"; shift 2 ;;
    --token) TOKEN="${2:-}"; shift 2 ;;
    --token-file) TOKEN_FILE="${2:-}"; shift 2 ;;
    --interval) INTERVAL="${2:-}"; shift 2 ;;
    --compose-dir) COMPOSE_DIR="${2:-}"; shift 2 ;;
    --source) SOURCE="${2:-}"; shift 2 ;;
    --uninstall) UNINSTALL=1; shift ;;
    --purge) PURGE=1; shift ;;
    -h|--help) sed -n '2,17p' "$0" 2>/dev/null || true; exit 0 ;;
    *) die "Unknown option: $1" ;;
  esac
done

[[ $EUID -eq 0 ]] || die "Run as root (sudo)"

if [[ $UNINSTALL -eq 1 ]]; then
  say "Removing the DheeneX agent"
  systemctl disable --now dheenex-agent.service 2>/dev/null || true
  rm -f "$UNIT"
  systemctl daemon-reload
  rm -rf "$INSTALL_DIR/actions" "$INSTALL_DIR"/*.mjs "$INSTALL_DIR"/*.yaml "$INSTALL_DIR/README.md"
  if [[ $PURGE -eq 1 ]]; then rm -rf "$INSTALL_DIR" "$CONFIG"; say "Config and state removed"; fi
  say "Done. Running app containers were not touched."
  exit 0
fi

if [[ -n "$TOKEN_FILE" ]]; then TOKEN="$(tr -d '[:space:]' < "$TOKEN_FILE")"; fi
[[ "$API" =~ ^https?://[A-Za-z0-9.:-]+(/[A-Za-z0-9._/-]*)?$ ]] || die "--api must be the API address, e.g. https://api.example.com"
[[ "$API" == https://* || "$API" =~ ^http://(localhost|127\.0\.0\.1)(:|/|$) ]] || die "--api must use https://"
[[ "$TOKEN" =~ ^dxa_[A-Za-z0-9_-]{20,120}$ ]] || die "--token must be the agent token from Super Admin → Servers (starts with dxa_)"
[[ "$INTERVAL" =~ ^[0-9]{2,3}$ ]] || die "--interval must be 10-600 seconds"

# Node 20+ (the agent uses fetch and AbortSignal.timeout, no npm packages)
NODE="$(command -v node || true)"
if [[ -z "$NODE" ]] || (( $("$NODE" -p 'process.versions.node.split(".")[0]') < 20 )); then
  die "Node.js 20 or newer is required (e.g. apt install nodejs from NodeSource, or use the distro's nodejs >= 20)"
fi
command -v docker >/dev/null || say "Warning: docker not found; container metrics and deploy actions will not work"

say "Installing to $INSTALL_DIR"
install -d -m 0755 "$INSTALL_DIR" "$INSTALL_DIR/actions"
install -d -m 0700 "$INSTALL_DIR/state"
install -d -m 0755 "$INSTALL_DIR/state/proxy"
# Copy from the checkout this script sits in; when piped from curl there is none, so download instead
HERE=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" && -f "$(dirname "${BASH_SOURCE[0]}")/dheenex-agent.mjs" ]]; then
  HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  # Run from the installed copy: download fresh files rather than copying files onto themselves
  if [[ "$HERE" == "$INSTALL_DIR" ]]; then HERE=""; fi
fi
for f in "${FILES[@]}"; do
  if [[ -n "$HERE" && -f "$HERE/$f" ]]; then
    install -m 0644 "$HERE/$f" "$INSTALL_DIR/$f"
  else
    curl -fsSL --proto '=https' --tlsv1.2 "$SOURCE/$f" -o "$INSTALL_DIR/$f.tmp" || die "Could not download $SOURCE/$f"
    mv -f "$INSTALL_DIR/$f.tmp" "$INSTALL_DIR/$f"
    chmod 0644 "$INSTALL_DIR/$f"
  fi
done
chmod 0755 "$INSTALL_DIR"/actions/*.sh "$INSTALL_DIR/dheenex-agent.mjs" "$INSTALL_DIR/install.sh"
chown -R root:root "$INSTALL_DIR"

# Upstream files the edge includes; until the first blue-green deploy they point at the single-colour stack
PROXY_DIR="$INSTALL_DIR/state/proxy"
if [[ ! -f "$PROXY_DIR/upstreams.conf" ]]; then
  cat > "$PROXY_DIR/upstreams.conf" <<'EOF'
# Written by the DheeneX agent (deploy/agent). Active: legacy
upstream dheenex_api   { server server:5000; keepalive 32; }
upstream dheenex_admin { server admin:3000; keepalive 16; }
upstream dheenex_site  { server site:3100; keepalive 32; }
EOF
fi
if [[ ! -f "$PROXY_DIR/upstreams.caddy" ]]; then
  cat > "$PROXY_DIR/upstreams.caddy" <<'EOF'
# Written by the DheeneX agent (deploy/agent). Active: legacy
(dheenex_api) {
	reverse_proxy server:5000 {
		import proxy_headers
	}
}
(dheenex_admin) {
	reverse_proxy admin:3000 {
		import proxy_headers
	}
}
(dheenex_site) {
	reverse_proxy site:3100 {
		import proxy_headers
	}
}
EOF
fi

say "Writing $CONFIG (readable by root only)"
umask 077
KEEP=""
if [[ -f "$CONFIG" ]]; then
  # Keep the optional settings an admin added; replace the four managed ones
  KEEP="$(grep -vE '^[[:space:]]*(API_URL|AGENT_TOKEN|INTERVAL|DHEENEX_COMPOSE_DIR)[[:space:]]*=' "$CONFIG" | grep -vE '^# Managed by install.sh' || true)"
fi
{
  echo "# Managed by install.sh: API_URL, AGENT_TOKEN, INTERVAL, DHEENEX_COMPOSE_DIR. Other settings: see README.md"
  echo "API_URL=$API"
  echo "AGENT_TOKEN=$TOKEN"
  echo "INTERVAL=$INTERVAL"
  echo "DHEENEX_COMPOSE_DIR=$COMPOSE_DIR"
  if [[ -n "$KEEP" ]]; then printf '%s\n' "$KEEP"; fi
} > "$CONFIG.tmp"
chmod 0600 "$CONFIG.tmp"
mv -f "$CONFIG.tmp" "$CONFIG"
umask 022

say "Installing the systemd service"
cat > "$UNIT" <<EOF
[Unit]
Description=DheeneX server agent (metrics and deployments)
After=network-online.target docker.service
Wants=network-online.target

[Service]
Type=simple
ExecStart=$NODE $INSTALL_DIR/dheenex-agent.mjs --config $CONFIG
Environment=STATE_DIR=$INSTALL_DIR/state
Restart=always
RestartSec=10
# Root is needed for docker; the agent only runs the fixed scripts in $INSTALL_DIR/actions
User=root
NoNewPrivileges=true
PrivateTmp=true
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable dheenex-agent.service >/dev/null
systemctl restart dheenex-agent.service

say "Sending a first report"
if "$NODE" "$INSTALL_DIR/dheenex-agent.mjs" --config "$CONFIG" --once --dry-run >/dev/null 2>&1; then
  say "Done. The server shows as Online in Super Admin → Servers within a minute."
else
  say "Installed, but the first report failed: check 'journalctl -u dheenex-agent -n 50'"
fi
