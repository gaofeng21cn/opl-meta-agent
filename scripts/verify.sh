#!/usr/bin/env bash
set -euo pipefail

lane="${1:-smoke}"

case "${lane}" in
  smoke)
    scripts/repo-hygiene.sh
    ;;
  full)
    scripts/repo-hygiene.sh
    npm run test:full
    ;;
  cleanup|fix|hygiene:fix)
    scripts/repo-hygiene.sh
    ;;
  *)
    echo "Unknown lane: ${lane}" >&2
    echo "Usage: scripts/verify.sh [smoke|full|cleanup]" >&2
    exit 1
    ;;
esac
