#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
for required in python3 ssh-keygen openssl; do
  if ! command -v "$required" >/dev/null 2>&1; then
    echo "Falta instalar: $required" >&2
    exit 1
  fi
done
mkdir -p .secrets/ssh .secrets/tls
for key in mysql_root_password mysql_app_password admin_password flask_secret; do
  if [[ ! -s ".secrets/$key" ]]; then
    python3 -c 'import secrets,sys;open(sys.argv[1],"w").write(secrets.token_urlsafe(28)+"\n")' ".secrets/$key"
  fi
done
if [[ ! -s .secrets/ssh/id_ed25519 ]]; then
  ssh-keygen -q -t ed25519 -f .secrets/ssh/id_ed25519 -N '' -C 'logistica-almacen-lab'
fi
cp .secrets/ssh/id_ed25519.pub .secrets/ssh/authorized_keys
chmod 600 .secrets/ssh/id_ed25519 .secrets/ssh/authorized_keys
if [[ ! -s .secrets/tls/localhost.crt || ! -s .secrets/tls/localhost.key ]]; then
  openssl req -x509 -nodes -days 90 -newkey rsa:2048 \
    -keyout .secrets/tls/localhost.key -out .secrets/tls/localhost.crt \
    -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' \
    >/dev/null 2>&1
fi
ROOT="$(pwd)"
cat > .secrets/ssh/config <<CONFIG
Host almacen-bastion
  HostName 127.0.0.1
  Port 2222
  User ops
  IdentityFile $ROOT/.secrets/ssh/id_ed25519
  IdentitiesOnly yes
  StrictHostKeyChecking accept-new

Host almacen-interno
  HostName ops-server
  User ops
  IdentityFile $ROOT/.secrets/ssh/id_ed25519
  IdentitiesOnly yes
  ProxyJump almacen-bastion
  StrictHostKeyChecking accept-new
CONFIG
chmod 600 .secrets/ssh/config
printf '\nPreparación terminada. No compartas el contenido de .secrets.\n'
printf 'Usuario web: admin\n'
printf 'Para consultar la contraseña local: cat .secrets/admin_password\n'
printf 'Para iniciar: docker compose up -d --build\n'
