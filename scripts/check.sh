#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo '=== CONTENEDORES ==='
docker compose ps
echo
echo '=== REDES ==='
docker network ls --filter label=com.docker.compose.project=logistica-almacen
echo
echo '=== DNS INTERNO backend -> db ==='
docker compose exec -T backend getent hosts db
echo
echo '=== DNS INTERNO bastion -> ops-server ==='
docker compose exec -T bastion getent hosts ops-server
echo
echo '=== API CON BALANCEO ==='
for i in {1..8}; do curl -fsS http://localhost:8080/api/health; echo; done
echo
echo '=== PUERTOS ==='
echo 'Solo el gateway (8080/8443) y el bastión (2222) deben publicar puertos.'
docker compose ps --format json | python3 -c 'import json,sys; raw=sys.stdin.read().strip(); rows=json.loads(raw) if raw.startswith("[") else [json.loads(x) for x in raw.splitlines() if x.strip()]; [print(x.get("Service"),x.get("Publishers")) for x in rows]'
