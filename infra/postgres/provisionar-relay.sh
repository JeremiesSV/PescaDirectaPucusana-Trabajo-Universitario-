#!/bin/sh
set -eu

: "${RELAY_DB_USER:?Configura RELAY_DB_USER}" "${RELAY_DB_PASSWORD:?Configura RELAY_DB_PASSWORD}"
if [ "$RELAY_DB_USER" = "$CORE_DB_USER" ] || [ "$RELAY_DB_USER" = "$NOTIF_DB_USER" ] ||
   [ "$RELAY_DB_USER" = "$POSTGRES_USER" ] || [ "$RELAY_DB_USER" = "${TEST_DB_USER:-}" ]; then
    echo "El relay necesita un rol exclusivo." >&2
    exit 1
fi
case "$RELAY_DB_PASSWORD" in CAMBIAR_*) exit 1;; esac
if [ "${#RELAY_DB_PASSWORD}" -lt 32 ]; then
    echo "La clave del relay requiere al menos 32 caracteres." >&2
    exit 1
fi
psql -Xq --no-password --username "$POSTGRES_USER" --dbname pesca_core --set ON_ERROR_STOP=1 <<'SQL'
\getenv rol RELAY_DB_USER
\getenv clave RELAY_DB_PASSWORD
SELECT format('CREATE ROLE %I LOGIN NOINHERIT PASSWORD %L', :'rol', :'clave')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'rol') \gexec
GRANT CONNECT ON DATABASE pesca_core TO :"rol";
GRANT USAGE ON SCHEMA public TO :"rol";
GRANT SELECT (id, contenido, publicado, intentos), UPDATE (publicado, intentos)
 ON public.registros_outbox TO :"rol";
SQL
