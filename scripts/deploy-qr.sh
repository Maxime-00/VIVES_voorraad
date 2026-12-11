#!/usr/bin/env bash
set -euo pipefail

usage() {
    echo "Gebruik: bash scripts/deploy-qr.sh --po-id <intern-po-id> | --dry-run"
}

if [[ $# == 1 && $1 == --help ]]; then
    usage
    exit 0
fi

base=(docker compose --profile qr-dry-run -f docker-compose.yml)
live=("${base[@]}" -f deploy/compose.qr-live.yml)

start_qr() {
    "$@" up -d --no-deps --no-build --wait --wait-timeout 90 qr-web
}

check_health() {
    local mode=$1
    shift
    "$@" exec -T qr-web python -m scripts.qr_vm_check --health "$mode"
}

case "${1:-}" in
    --po-id)
        if [[ $# != 2 || ! ${2:-} =~ ^[1-9][0-9]*$ ]]; then
            usage >&2
            exit 2
        fi
        export OPEN_PO_ID="$2" QR_DRY_RUN=false
        ;;
    --dry-run)
        if [[ $# != 1 ]]; then
            usage >&2
            exit 2
        fi
        export QR_DRY_RUN=true
        ;;
    *)
        usage >&2
        exit 2
        ;;
esac

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

if [[ $QR_DRY_RUN == true ]]; then
    "${base[@]}" config --quiet
    "${base[@]}" build qr-web
    start_qr "${base[@]}"
    check_health dry-run "${base[@]}"
    exit 0
fi

"${live[@]}" config --quiet
"${live[@]}" build qr-web
"${live[@]}" run --rm --no-deps -T qr-web python -m scripts.qr_vm_check --preflight

if start_qr "${live[@]}" && check_health live "${live[@]}"; then
    exit 0
fi

echo "Live uitrol mislukt. QR-web terugzetten naar dry-run." >&2
export QR_DRY_RUN=true
if ! start_qr "${base[@]}" || ! check_health dry-run "${base[@]}"; then
    echo "Dry-run kon niet worden bevestigd. QR-web stoppen." >&2
    "${base[@]}" stop qr-web
fi
exit 1
