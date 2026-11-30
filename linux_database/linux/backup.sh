#!/usr/bin/env bash
# Krypteret backup af PostgreSQL + automatisk test af at en restore virker.
# Kør som brugeren "rygbackup". Fejl => exit 1 (så systemd/journalctl viser det).
set -euo pipefail
cd /    # rygbackup har ikke adgang til den mappe, man står i (fx /home/bilal92)

DB_NAME="${DB_NAME:-roegfri_db}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/rygestop}"
PASS_FILE="${PASS_FILE:-/etc/rygbackup/backup.pass}"
KEEP_DAYS="${KEEP_DAYS:-14}"
REMOTE="${REMOTE:-}"                      # fx backup@10.2.10.5:/srv/rygestop-backups/  (tom = spring over)
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT="$BACKUP_DIR/${DB_NAME}_${STAMP}.dump.enc"
RESTORE_DB="restore_test_$$"
WORKDIR=""

log()  { logger -t rygestop-backup -p user.info "$*"; echo "$(date -Is) $*"; }
fail() { logger -t rygestop-backup -p user.err "FEJL: $*"; echo "$(date -Is) FEJL: $*" >&2; exit 1; }

cleanup() {
    dropdb --if-exists "$RESTORE_DB" >/dev/null 2>&1 || true
    [ -n "$WORKDIR" ] && rm -rf "$WORKDIR"
    rm -f "$OUT.partial"
}
trap cleanup EXIT
trap 'fail "scriptet stoppede på linje $LINENO"' ERR

[ -r "$PASS_FILE" ] || fail "kan ikke læse kodefilen $PASS_FILE"
[ -d "$BACKUP_DIR" ] || fail "backupmappen $BACKUP_DIR findes ikke"
WORKDIR="$(mktemp -d)"

count_tables() {   # udskriver "tabel antal_rækker" for alle tabeller i databasen $1
    local db="$1" t
    for t in $(psql -d "$db" -Atc "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1"); do
        echo "$t $(psql -d "$db" -Atc "SELECT count(*) FROM public.\"$t\"")"
    done
}

# 1) Dump og kryptér i ét skridt (ukrypteret data rammer aldrig disken)
log "Starter backup af $DB_NAME"
pg_dump -Fc -d "$DB_NAME" \
  | openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt -pass "file:$PASS_FILE" -out "$OUT.partial"
[ -s "$OUT.partial" ] || fail "backupfilen er tom"

# 2) Restore-test: dekryptér, gendan til en midlertidig database og sammenlign
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -pass "file:$PASS_FILE" \
    -in "$OUT.partial" -out "$WORKDIR/dump.pgc" || fail "dekryptering fejlede (forkert kode eller ødelagt fil)"
createdb "$RESTORE_DB"
pg_restore --no-owner --no-privileges -d "$RESTORE_DB" "$WORKDIR/dump.pgc" || fail "pg_restore fejlede"

SRC="$(count_tables "$DB_NAME")"
DST="$(count_tables "$RESTORE_DB")"
[ -n "$SRC" ] || fail "databasen $DB_NAME har ingen tabeller"
[ "$SRC" = "$DST" ] || fail "restore matcher ikke originalen. Original: [$SRC] Gendannet: [$DST]"
log "Restore-test OK ($(echo "$SRC" | wc -l) tabeller sammenlignet)"

# 3) Først nu får filen sit rigtige navn, så mappen kun indeholder verificerede backups
mv "$OUT.partial" "$OUT"
( cd "$BACKUP_DIR" && sha256sum "$(basename "$OUT")" > "$(basename "$OUT").sha256" )
log "Backup gemt: $OUT ($(du -h "$OUT" | cut -f1))"

# 4) Kopiér til backupmaskinen i LAN 2 (kun hvis REMOTE er sat)
if [ -n "$REMOTE" ]; then
    scp -q -o BatchMode=yes "$OUT" "$OUT.sha256" "$REMOTE" || fail "kopiering til $REMOTE fejlede"
    log "Kopieret til $REMOTE"
fi

# 5) Slet gamle backups
find "$BACKUP_DIR" -name "${DB_NAME}_*.dump.enc*" -mtime "+$KEEP_DAYS" -delete
log "Færdig"
