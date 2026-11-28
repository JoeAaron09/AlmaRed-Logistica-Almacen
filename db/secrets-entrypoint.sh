#!/bin/sh
set -eu
# Guardar secretos del bind mount como archivos aptos para el usuario mysql
# antes de que la entrada oficial de MySQL cambie de root al usuario mysql.
mkdir -p /run/mysqlsecrets
chown mysql:mysql /run/mysqlsecrets
chmod 700 /run/mysqlsecrets
for key in mysql_root_password mysql_app_password; do
  cp "/run/secrets/$key" "/run/mysqlsecrets/$key"
  chown mysql:mysql "/run/mysqlsecrets/$key"
  chmod 400 "/run/mysqlsecrets/$key"
done
export MYSQL_ROOT_PASSWORD_FILE=/run/mysqlsecrets/mysql_root_password
export MYSQL_PASSWORD_FILE=/run/mysqlsecrets/mysql_app_password
exec /usr/local/bin/docker-entrypoint.sh "$@"
