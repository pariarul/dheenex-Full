#!/bin/sh
# One-time: issue the platform certificate (apex + wildcard) with a Cloudflare DNS-01 challenge.
# Run from deploy/compose/ on the VPS BEFORE the first `docker compose up` (nginx needs the files to start):
#
#   cp certbot/cloudflare.ini.example certbot/cloudflare.ini && chmod 600 certbot/cloudflare.ini   # add the token
#   sh certbot/init-wildcard.sh
#
# The API token needs only Zone:DNS:Edit on the platform zone.
set -eu
cd "$(dirname "$0")/.."
[ -f .env ] && . ./.env
: "${PLATFORM_DOMAIN:?set PLATFORM_DOMAIN in .env}"
: "${ACME_EMAIL:?set ACME_EMAIL in .env}"
[ -f certbot/cloudflare.ini ] || { echo "certbot/cloudflare.ini is missing" >&2; exit 1; }

STAGING_FLAG=""
[ "${ACME_STAGING:-false}" = "true" ] && STAGING_FLAG="--staging"

docker compose -f compose.prod.yaml run --rm --no-deps --entrypoint certbot certbot \
  certonly --dns-cloudflare --dns-cloudflare-credentials /etc/cloudflare/cloudflare.ini \
  --dns-cloudflare-propagation-seconds 30 \
  -d "$PLATFORM_DOMAIN" -d "*.$PLATFORM_DOMAIN" --cert-name "$PLATFORM_DOMAIN" \
  --email "$ACME_EMAIL" --agree-tos --non-interactive $STAGING_FLAG
