#!/usr/bin/env bash
# Produce an authenticated, encrypted snapshot from the atomic absence store.
set -euo pipefail
umask 077
source_file=${1:-/opt/horizon-tracker/state/absences.json}
cert=${2:-/etc/horizon-tracker/backup-cert.pem}
target=${3:-/var/backups/horizon-tracker}
test -s "$source_file" && test ! -L "$source_file" || exit 1
openssl x509 -in "$cert" -noout -checkend 86400 >/dev/null
tmp=$(mktemp "$target/.encrypt.XXXXXXXX")
trap 'rm -f "$tmp"' EXIT
openssl cms -encrypt -binary -aes-256-gcm -outform DER -recip "$cert" \
    -keyopt rsa_padding_mode:oaep -in "$source_file" -out "$tmp"
test -s "$tmp"
mv -f "$tmp" "$target/absences-$(date -u +%Y%m%dT%H%M%SZ).cms"
find "$target" -maxdepth 1 -name 'absences-????????T??????Z.cms' -type f -mtime +30 -delete
