#!/bin/sh
set -eu

if [ "${CREATE_TEST_DB:-false}" = true ]; then
    if [ "${APP_ENV:-development}" != development ]; then
        echo "La base de pruebas requiere APP_ENV=development." >&2
        exit 1
    fi
    : "${TEST_DB_USER:?}" "${TEST_DB_PASSWORD:?}"
    if [ "$TEST_DB_USER" = "$CORE_DB_USER" ] || [ "$TEST_DB_USER" = "$NOTIF_DB_USER" ] ||
       [ "$TEST_DB_USER" = "$POSTGRES_USER" ]; then
        echo "El rol de pruebas debe ser exclusivo." >&2
        exit 1
    fi
fi
if [ "$CORE_DB_USER" = "$NOTIF_DB_USER" ] || [ "$CORE_DB_USER" = "$POSTGRES_USER" ] ||
   [ "$NOTIF_DB_USER" = "$POSTGRES_USER" ]; then
    echo "Cada base requiere un rol exclusivo." >&2
    exit 1
fi
if [ "${APP_ENV:-development}" = production ]; then
    for clave in "$POSTGRES_PASSWORD" "$CORE_DB_PASSWORD" "$NOTIF_DB_PASSWORD"; do
        case "$clave" in CAMBIAR_*) echo "Falta configurar una contraseña." >&2; exit 1;; esac
        if [ "${#clave}" -lt 32 ]; then
            echo "La contraseña de producción debe tener al menos 32 caracteres." >&2
            exit 1
        fi
    done
fi

crear_base() {
    PDP_INIT_ROL="$1" PDP_INIT_CLAVE="$2" PDP_INIT_BASE="$3" \
        psql -Xq --no-password --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
        --set ON_ERROR_STOP=1 <<'SQL'
\getenv rol PDP_INIT_ROL
\getenv clave PDP_INIT_CLAVE
\getenv base PDP_INIT_BASE
SELECT format('CREATE ROLE %I LOGIN PASSWORD %L', :'rol', :'clave')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'rol') \gexec
SELECT format('CREATE DATABASE %I OWNER %I', :'base', :'rol')
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = :'base') \gexec
REVOKE CONNECT ON DATABASE :"base" FROM PUBLIC;
SQL
}
crear_base "$CORE_DB_USER" "$CORE_DB_PASSWORD" pesca_core
crear_base "$NOTIF_DB_USER" "$NOTIF_DB_PASSWORD" pesca_notifications
if [ "${CREATE_TEST_DB:-false}" = true ]; then
    crear_base "$TEST_DB_USER" "$TEST_DB_PASSWORD" pesca_core_test
fi
