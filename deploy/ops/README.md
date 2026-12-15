# Dedicated host handover

These files supplement the five units in `deploy/`. Keep them outside the checkout on the
target so that deploying an existing tag cannot remove them. The application version stays
at the verified release throughout the move.

## Install and verify

Use a system account named `horizon` and its existing state directory. Verify the Chrome
repository signature, install Chrome and use the locked Python environment described in
[the deployment guide](../../docs/guides/deployment.md). The timers and bot must be inactive
at this point. Run the following from this directory as the host administrator with the
public backup certificate as the first argument of the installation shell.

```bash
set -eu
install -d -m 0755 /usr/local/libexec /etc/horizon-tracker
install -m 0644 "$1" /etc/horizon-tracker/backup-cert.pem
install -d -o horizon -g horizon -m 0700 /var/backups/horizon-tracker
install -m 0755 backup.sh /usr/local/libexec/ht-state-backup
install -m 0755 check_host.py /usr/local/libexec/ht-check-host
install -m 0644 ht-*.service ht-*.timer /etc/systemd/system/
for unit in horizon-checkin horizon-checkout; do
    dir="/etc/systemd/system/$unit.service.d"
    install -d -m 0755 "$dir"
    install -m 0644 completion.conf "$dir/ht015-completion.conf"
done
systemctl daemon-reload
systemd-analyze verify /etc/systemd/system/ht-*.service /etc/systemd/system/ht-*.timer
systemctl start ht-state-backup.service
systemctl enable --now ht-state-backup.timer ht-health.timer
systemctl start ht-health.service
journalctl -u ht-health.service -n 8 --no-pager
```

The backup timer runs at 02:15 Moscow time. Each snapshot contains the whole absence book
and its ID counter, encrypted with CMS AES-256-GCM and RSA-OAEP. Only the public certificate
belongs on this VPS. Successful runs prune snapshots older than 30 full days. Copy recent
ciphertext off the host independently. Save the recovery key separately in the owner's
secure storage. Neither the environment file nor screenshots enter this backup.

Use OpenSSL 3 on a trusted recovery computer. Decrypt into a private temporary directory.
Check the exit code and digest before restoring the file as `horizon:horizon`, mode 0600.
Never overwrite the live state during a test restore.

```bash
set -eu
umask 077
restore_dir=$(mktemp -d)
openssl cms -decrypt -binary -inform DER -in "$snapshot" -inkey "$private_key" \
    -recip "$certificate" -out "$restore_dir/absences.json"
shasum -a 256 "$restore_dir/absences.json"
```

## Stage an existing release when upstream Git is unreliable

Run this on a trusted workstation with a clean copy of the public release history. Set
`tag` to the reviewed version, `expected` to the full commit ID verified by the successful
Release run and `config` to the SSH configuration for the target. The staging operation
imports objects only. The Release workflow still verifies ancestry, version and CI and
checks out its own verified commit.

```bash
set -euo pipefail
: "${tag:?set tag}" "${expected:?set expected}" "${config:?set config}"
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]
[[ "$expected" =~ ^[0-9a-f]{40}$ ]]
test "$(git rev-parse "refs/tags/$tag^{commit}")" = "$expected"
umask 077
tmp=$(mktemp -d)
trap 'rm -f "$tmp/release.bundle"; rmdir "$tmp"' EXIT
git bundle create "$tmp/release.bundle" "refs/tags/$tag"
git bundle verify "$tmp/release.bundle"
ssh -F "$config" -o BatchMode=yes -o StrictHostKeyChecking=yes horizon \
  "sudo -u horizon -H bash -eu -c '
    cd /opt/horizon-tracker
    tmp=\$(mktemp -d)
    trap \"rm -f \$tmp/release.bundle && rmdir \$tmp\" EXIT
    cat > \$tmp/release.bundle
    git bundle verify \$tmp/release.bundle
    git fetch --no-tags --no-write-fetch-head \$tmp/release.bundle refs/tags/$tag
    git cat-file -e $expected^{commit}
  '" < "$tmp/release.bundle"
```

Check availability of any new locked dependencies separately. The first release on a
fresh host requires the application checkout and runtime already in place. Staging a
commit cannot fix an unavailable dependency index.

## Cutover

1. Agree a window outside both scheduled runs. Check that neither oneshot is active and that
   no Release run is queued. Prepare the previous host settings and a tested rollback key.
2. Confirm the approved gateway, verify the public client and the login form. Check the
   dedicated bot identity, authorised chat, timezone and SSH host fingerprint. Keep the
   recovery key and the temporary administrator key separate from the deploy key.
3. Disable the old Horizon timers and bot with the owner's approval. Leave the neighbouring
   service untouched. Copy the final absence file over SSH and verify its digest, schema,
   ownership and permissions even if the list is empty. Refresh the encrypted backup.
4. Use the protected GitHub Environment and the reviewed release workflow from main. Verify
   that the smoke step suppresses private output. Redeploy the same existing tag. This starts
   the new Telegram poller immediately. Verify one reply per command and no 409 conflicts.
5. Run the probe and dry runs. Agree real desktop actions with the owner. Verify the
   morning disconnect, Windows sign-out and records externally before enabling the schedule.
6. On the new VPS only, enable both timers and check their next trigger times. Create
   `/etc/horizon-tracker/live-since` with `touch` once at activation. Preserve its timestamp
   through reboots and deployments. Confirm the ten-minute check with `systemctl start ht-health`.
7. Verify independent off-host alert delivery and off-host backup collection. Observe five
   working days before asking the owner to retire the former installation.

## Monitoring and rollback

The health job runs every ten minutes. It checks available memory, free storage and backup
freshness. With the activation marker present it also checks the bot, both timers and the
most recent expected completion after each one-hour deadline. A successful deliberate skip
counts as completion. The journal records problems and the unit fails. An independent
monitor must detect host outages and deliver external alerts.

To roll back, stop the new timers and poller, check for running jobs, archive the activation
marker, and synchronise any newer state back to the old host. Restore the previous deployment
target and release. Ensure the dedicated bot has exactly one poller. Re-enable the old
schedule only after verifying the next trigger times and the state digest. Avoid replaying
a completed check-in or checkout.
