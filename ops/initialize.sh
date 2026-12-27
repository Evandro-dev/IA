#!/bin/sh
set -eu

export PGPASSWORD="$(cat /run/secrets/postgres_password)"
export IA_PASSWORD="$(cat /run/secrets/ia_password)"

psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --no-password --set ON_ERROR_STOP=1 <<'SQL'
\getenv app_password IA_PASSWORD
CREATE ROLE ia LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD :'app_password';
GRANT CONNECT ON DATABASE ia TO ia;
GRANT USAGE, CREATE ON SCHEMA public TO ia;
SQL

unset IA_PASSWORD
unset PGPASSWORD
