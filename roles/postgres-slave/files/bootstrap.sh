# Executed by sh -ec inside the Debian PostgreSQL image.
cd "$PGDATA"
entries=$(ls -A)
if [ -z "$entries" ]; then
    chown postgres:postgres .
    chmod 0700 .
    export PGPASSFILE=/etc/postgresql/private/replication.pgpass PGSSLMODE="$4"
    # Keep recovery settings in the managed configuration instead of using -R.
    gosu postgres pg_basebackup -w -h "$1" -p "$2" -U "$3" -D "$PGDATA" -X stream -S "$5"
    gosu postgres touch standby.signal
    echo 'standby seeded'
fi

if [ ! -s PG_VERSION ] || [ "$(cat PG_VERSION)" != "$PG_MAJOR" ] || [ ! -f standby.signal ] || [ ! -s global/pg_control ]; then
    echo "Refusing to use incomplete, promoted or incompatible PGDATA" >&2
    exit 1
fi
if grep -Eiq '^[[:space:]]*(primary_conninfo|primary_slot_name)[[:space:]]*=' postgresql.auto.conf; then
    echo "Remove conflicting recovery settings from postgresql.auto.conf before deploying" >&2
    exit 1
fi
