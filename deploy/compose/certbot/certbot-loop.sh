#!/bin/sh
# Long-running certbot companion for the nginx profile (compose.prod.yaml, service `certbot`):
#  - every 12 h: renew every certificate that is due (wildcard via Cloudflare DNS-01, custom domains via webroot);
#  - every SYNC_MINUTES (default 15): issue certificates for newly verified custom domains.
# Nginx picks up new custom-domain certificates by SNI at once and reloads itself every 6 h for renewals.
set -eu

LIVE=/etc/letsencrypt/live
FAILED=/etc/letsencrypt/failed
mkdir -p "$FAILED" /var/www/certbot
: "${ACME_EMAIL:?ACME_EMAIL is required}"
: "${INFRA_TOKEN:?INFRA_TOKEN is required (shared with the server)}"
API="${API_INTERNAL_URL:-http://server:5000}"
SYNC_MINUTES="${SYNC_MINUTES:-15}"
STAGING_FLAG=""
[ "${ACME_STAGING:-false}" = "true" ] && STAGING_FLAG="--staging"

sync_custom_domains() {
  # One verified custom domain per line (server: GET /infra/tls/domains, token-protected, internal network only)
  domains=$(wget -q -O - --header "X-Infra-Token: ${INFRA_TOKEN}" "${API}/infra/tls/domains?format=text" 2>/dev/null) || {
    echo "certbot: could not list custom domains from ${API}"
    return 0
  }
  now=$(date +%s)
  for d in $domains; do
    case "$d" in *[!a-z0-9.-]*|"") continue ;; esac
    [ -d "$LIVE/$d" ] && continue
    # Back off a day after a failure (DNS not pointing here yet, Let's Encrypt rate limits)
    if [ -f "$FAILED/$d" ] && [ $((now - $(cat "$FAILED/$d"))) -lt 86400 ]; then continue; fi
    echo "certbot: issuing certificate for $d"
    if certbot certonly --webroot -w /var/www/certbot -d "$d" --cert-name "$d" \
         --email "$ACME_EMAIL" --agree-tos --non-interactive --keep-until-expiring $STAGING_FLAG; then
      rm -f "$FAILED/$d"
    else
      echo "$now" > "$FAILED/$d"
    fi
  done
}

last_renew=0
while :; do
  now=$(date +%s)
  if [ $((now - last_renew)) -ge 43200 ]; then
    certbot renew --quiet --webroot -w /var/www/certbot || echo "certbot: renew reported an error"
    last_renew=$now
  fi
  sync_custom_domains
  sleep $((SYNC_MINUTES * 60))
done
