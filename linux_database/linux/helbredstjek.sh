#!/usr/bin/env bash
# helbredstjek.sh: tjekker, om de fire enheder har meldt sig inden for MAKS_TIMER
# Exitkoder: 0 = alle OK, 1 = mindst én enhed tavs, 2 = teknisk fejl
set -uo pipefail

KONFIG="${1:-/etc/roegfri/helbredstjek.conf}"
TAG="roegfri-helbredstjek"

log() {
    logger -t "$TAG" -p "user.$1" "$2"
    [[ -t 1 ]] && echo "[$1] $2"
}

if [[ ! -r "$KONFIG" ]]; then
    log err "Kan ikke læse konfigurationsfilen $KONFIG"
    exit 2
fi
# shellcheck source=/dev/null
source "$KONFIG"

if ! data=$(psql -d "$DB_NAVN" -At -F ' ' -c \
    "SELECT enhed, floor(extract(epoch FROM now() - sidst_set) / 3600)::int FROM enhed_status;" 2>&1); then
    log err "Kunne ikke hente data fra databasen: $data"
    exit 2
fi

antal=0
tavse=0
for enhed in $FORVENTEDE_ENHEDER; do
    antal=$((antal + 1))
    timer=$(awk -v e="$enhed" '$1 == e {print $2}' <<< "$data")
    if [[ -z "$timer" ]]; then
        log warning "$enhed findes ikke i databasen"
        tavse=$((tavse + 1))
    elif (( timer >= MAKS_TIMER )); then
        log warning "$enhed har ikke meldt sig i $timer timer"
        tavse=$((tavse + 1))
    else
        log info "$enhed OK, sidst set for $timer timer siden"
    fi
done

if (( tavse > 0 )); then
    log warning "$tavse af $antal enheder har ikke meldt sig inden for $MAKS_TIMER timer"
    exit 1
fi

log info "Alle $antal enheder har meldt sig inden for $MAKS_TIMER timer"
exit 0
