#!/bin/sh
set -eu
# Compose usa bind mounts para secretos locales; el proceso de inicio (root)
# copia las credenciales a tmpfs privado antes de ejecutar Python como usuario app.
mkdir -p /run/appsecrets
chown app:app /run/appsecrets
chmod 700 /run/appsecrets
for key in mysql_app_password admin_password flask_secret; do
    cp "/run/secrets/$key" "/run/appsecrets/$key"
    chown app:app "/run/appsecrets/$key"
    chmod 400 "/run/appsecrets/$key"
done
export DB_PASSWORD_FILE=/run/appsecrets/mysql_app_password
export ADMIN_PASSWORD_FILE=/run/appsecrets/admin_password
export FLASK_SECRET_FILE=/run/appsecrets/flask_secret
gosu app python init_admin.py
exec gosu app gunicorn --workers 2 --bind 0.0.0.0:8000 --access-logfile - --error-logfile - app:app
