#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
BACKEND_ID="$(docker compose ps -q backend | head -n1)"
if [[ -z "$BACKEND_ID" ]]; then echo 'No hay backend activo' >&2; exit 1; fi
printf 'Captura de tráfico hacia MySQL (puerto 3306).\n'
printf 'Abre otra terminal y registra un movimiento en http://localhost:8080.\n'
printf 'Detén esta captura con Ctrl+C.\n\n'
exec docker run --rm -it --network "container:${BACKEND_ID}" \
  --cap-add NET_RAW --cap-add NET_ADMIN \
  nicolaka/netshoot tcpdump -i any -nn 'tcp port 3306'
