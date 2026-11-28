# Shared helpers for deploy.sh / rollback.sh / restart.sh. Sourced, never run on its own.
# Settings come from /etc/dheenex-agent.env, read key by key (the file is never executed):
#   DHEENEX_COMPOSE_DIR  deploy/compose of the checked-out repo (has compose.prod.yaml and .env)   [/opt/dheenex/deploy/compose]
#   EDGE                 nginx | caddy | none (default: whichever edge container of project "dheenex" is running)
#   KEEP_OLD_MINUTES     how long the old colour's admin + site stay up after a switch (0 = stop now)  [30]
#   HEALTH_TIMEOUT       seconds to wait for the new colour to become healthy                        [240]
#   MIGRATE_CHECK        1 = run `migrate check` with the new image before deploying                 [1]

set -Eeuo pipefail
umask 022

AGENT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CONFIG_FILE="${DHEENEX_AGENT_CONFIG:-/etc/dheenex-agent.env}"
STATE_DIR="${STATE_DIR:-/opt/dheenex-agent/state}"
PROXY_DIR="$STATE_DIR/proxy"
SERVICES=(server admin site)

log() { printf '[%s] %s\n' "$(date -u +%H:%M:%S)" "$*"; }
die() { log "ERROR: $*"; exit 1; }

# conf KEY DEFAULT: value of KEY from the config file (plain KEY=VALUE lines), or DEFAULT
conf() {
  local v=""
  if [[ -r "$CONFIG_FILE" ]]; then
    v="$(grep -E "^[[:space:]]*$1[[:space:]]*=" "$CONFIG_FILE" | tail -n 1 | cut -d= -f2- | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"\(.*\)"$/\1/' -e "s/^'\(.*\)'$/\1/")" || true
  fi
  printf '%s' "${v:-$2}"
}

COMPOSE_DIR="$(conf DHEENEX_COMPOSE_DIR /opt/dheenex/deploy/compose)"
KEEP_OLD_MINUTES="$(conf KEEP_OLD_MINUTES 30)"
HEALTH_TIMEOUT="$(conf HEALTH_TIMEOUT 240)"
MIGRATE_CHECK="$(conf MIGRATE_CHECK 1)"
[[ "$KEEP_OLD_MINUTES" =~ ^[0-9]{1,4}$ ]] || KEEP_OLD_MINUTES=30
[[ "$HEALTH_TIMEOUT" =~ ^[0-9]{1,4}$ ]] || HEALTH_TIMEOUT=240

[[ -f "$COMPOSE_DIR/compose.prod.yaml" ]] || die "compose.prod.yaml not found in $COMPOSE_DIR (set DHEENEX_COMPOSE_DIR)"
[[ -f "$COMPOSE_DIR/.env" ]] || die "$COMPOSE_DIR/.env not found"
command -v docker >/dev/null || die "docker is not installed"
mkdir -p "$PROXY_DIR"

valid_color() { [[ "$1" == "BLUE" || "$1" == "GREEN" ]]; }
lc() { printf '%s' "$1" | tr '[:upper:]' '[:lower:]'; }
other() { if [[ "$1" == "BLUE" ]]; then echo GREEN; else echo BLUE; fi; }

active_color() {
  local c=""
  [[ -r "$STATE_DIR/active-color" ]] && c="$(tr -d '[:space:]' < "$STATE_DIR/active-color")"
  if valid_color "$c"; then echo "$c"; fi
}

set_active_color() {
  printf '%s\n' "$1" > "$STATE_DIR/.active-color.tmp"
  mv -f "$STATE_DIR/.active-color.tmp" "$STATE_DIR/active-color"
}

# stack COLOR <compose args…>: docker compose for one colour stack (project dheenex-blue / dheenex-green)
stack() {
  local color="$1"; shift
  COLOR_LC="$(lc "$color")" APP_ENV_FILE="$COMPOSE_DIR/.env" \
    docker compose -p "dheenex-$(lc "$color")" -f "$AGENT_DIR/compose.bluegreen.yaml" --env-file "$COMPOSE_DIR/.env" "$@"
}

# main <compose args…>: the main stack (postgres, redis, edge, backup, and the single-colour app before blue-green)
main_stack() {
  docker compose -p dheenex -f "$COMPOSE_DIR/compose.prod.yaml" --env-file "$COMPOSE_DIR/.env" "$@"
}

# wait_healthy COLOR SERVICE: until the container's Docker health check passes (all images have one)
wait_healthy() {
  local color="$1" svc="$2" id st waited=0
  id="$(stack "$color" ps -q "$svc" | head -n 1)"
  [[ -n "$id" ]] || die "$svc ($color) has no container"
  while (( waited < HEALTH_TIMEOUT )); do
    st="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$id" 2>/dev/null || echo missing)"
    case "$st" in
      healthy) log "$svc ($color) is healthy"; return 0 ;;
      unhealthy|exited|dead|missing) docker logs --tail 40 "$id" 2>&1 || true; die "$svc ($color) is $st" ;;
    esac
    sleep 3
    waited=$(( waited + 3 ))
  done
  docker logs --tail 40 "$id" 2>&1 || true
  die "$svc ($color) not healthy after ${HEALTH_TIMEOUT}s"
}

# The API's own /health from inside its container, as a last check before traffic moves
check_api() {
  local id
  id="$(stack "$1" ps -q server | head -n 1)"
  docker exec "$id" node -e "fetch('http://127.0.0.1:'+(process.env.PORT||5000)+'/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))" \
    || die "GET /health failed on server ($1)"
  log "GET /health ok on server ($1)"
}

edge_kind() {
  local e
  e="$(conf EDGE auto)"
  if [[ "$e" == "auto" ]]; then
    if [[ -n "$(docker ps -q --filter label=com.docker.compose.project=dheenex --filter label=com.docker.compose.service=nginx)" ]]; then e=nginx
    elif [[ -n "$(docker ps -q --filter label=com.docker.compose.project=dheenex --filter label=com.docker.compose.service=caddy)" ]]; then e=caddy
    else e=none; fi
  fi
  echo "$e"
}

edge_container() {
  docker ps -q --filter label=com.docker.compose.project=dheenex --filter "label=com.docker.compose.service=$1" | head -n 1
}

# write_upstreams COLOR|legacy: the files the edge includes (see README "Edge set-up")
write_upstreams() {
  local s a t
  if [[ "$1" == "legacy" ]]; then s=server; a=admin; t=site
  else s="server-$(lc "$1")"; a="admin-$(lc "$1")"; t="site-$(lc "$1")"; fi
  cat > "$PROXY_DIR/.upstreams.conf.tmp" <<EOF
# Written by the DheeneX agent (deploy/agent). Active: $1
upstream dheenex_api   { server $s:5000; keepalive 32; }
upstream dheenex_admin { server $a:3000; keepalive 16; }
upstream dheenex_site  { server $t:3100; keepalive 32; }
EOF
  cat > "$PROXY_DIR/.upstreams.caddy.tmp" <<EOF
# Written by the DheeneX agent (deploy/agent). Active: $1
(dheenex_api) {
	reverse_proxy $s:5000 {
		import proxy_headers
	}
}
(dheenex_admin) {
	reverse_proxy $a:3000 {
		import proxy_headers
	}
}
(dheenex_site) {
	reverse_proxy $t:3100 {
		import proxy_headers
	}
}
EOF
}

# switch_proxy COLOR: swap the upstream files and reload the edge; on a failed reload put the old files back
switch_proxy() {
  local color="$1" kind id
  kind="$(edge_kind)"
  [[ -f "$PROXY_DIR/upstreams.conf" ]] && cp -f "$PROXY_DIR/upstreams.conf" "$PROXY_DIR/.upstreams.conf.bak"
  [[ -f "$PROXY_DIR/upstreams.caddy" ]] && cp -f "$PROXY_DIR/upstreams.caddy" "$PROXY_DIR/.upstreams.caddy.bak"
  write_upstreams "$color"
  mv -f "$PROXY_DIR/.upstreams.conf.tmp" "$PROXY_DIR/upstreams.conf"
  mv -f "$PROXY_DIR/.upstreams.caddy.tmp" "$PROXY_DIR/upstreams.caddy"
  case "$kind" in
    nginx)
      id="$(edge_container nginx)"
      if docker exec "$id" nginx -t && docker exec "$id" nginx -s reload; then log "nginx now sends traffic to $color"; return 0; fi
      ;;
    caddy)
      id="$(edge_container caddy)"
      if docker exec "$id" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile; then log "Caddy now sends traffic to $color"; return 0; fi
      ;;
    none)
      log "No nginx or caddy container found: upstream files written to $PROXY_DIR, nothing reloaded"
      return 0
      ;;
  esac
  log "Edge reload failed: restoring the previous upstreams"
  [[ -f "$PROXY_DIR/.upstreams.conf.bak" ]] && mv -f "$PROXY_DIR/.upstreams.conf.bak" "$PROXY_DIR/upstreams.conf"
  [[ -f "$PROXY_DIR/.upstreams.caddy.bak" ]] && mv -f "$PROXY_DIR/.upstreams.caddy.bak" "$PROXY_DIR/upstreams.caddy"
  case "$kind" in
    nginx) docker exec "$id" nginx -s reload || true ;;
    caddy) docker exec "$id" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile || true ;;
  esac
  return 1
}

# retire_old OLD_COLOR: the old API stops now (so cron jobs and queue workers never run twice); admin and site stay
# KEEP_OLD_MINUTES for a quick rollback, then stop-idle.sh stops them if that colour is still not live.
retire_old() {
  local old="$1"
  [[ -n "$(stack "$old" ps -q server)" ]] && { stack "$old" stop server || true; log "Stopped server ($old)"; }
  if (( KEEP_OLD_MINUTES == 0 )); then
    stack "$old" stop || true
    log "Stopped the $old stack (containers kept for rollback)"
  elif command -v systemd-run >/dev/null; then
    systemd-run --quiet --collect --unit "dheenex-retire-$(lc "$old")-$(date +%s)" --on-active="${KEEP_OLD_MINUTES}m" \
      /bin/bash "$AGENT_DIR/actions/stop-idle.sh" "$old" >/dev/null && log "$old admin + site stop in $KEEP_OLD_MINUTES minutes"
  else
    nohup bash -c "sleep $(( KEEP_OLD_MINUTES * 60 )); exec /bin/bash '$AGENT_DIR/actions/stop-idle.sh' '$old'" >/dev/null 2>&1 &
    log "$old admin + site stop in $KEEP_OLD_MINUTES minutes"
  fi
}

# Before the first blue-green switch the app runs as services of project "dheenex": stop them once a colour is live
retire_legacy() {
  local running
  running="$(main_stack ps -q server admin site 2>/dev/null || true)"
  if [[ -n "$running" ]]; then
    main_stack stop server admin site || true
    log "Stopped the single-colour server/admin/site of project dheenex (blue-green from now on)"
  fi
}
