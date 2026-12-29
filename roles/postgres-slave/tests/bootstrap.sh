#!/bin/sh
# Exercise the nonempty-volume guard without Docker or a database.
set -eu
script="$(dirname "$0")/../files/bootstrap.sh"
export PGDATA PG_MAJOR=16
PGDATA=$(mktemp -d)
trap 'rm -rf "$PGDATA"' EXIT
mkdir "$PGDATA/global"
echo 16 > "$PGDATA/PG_VERSION"
echo test > "$PGDATA/global/pg_control"
touch "$PGDATA/postgresql.auto.conf"

expect_refusal() {
    if sh -ec "$(cat "$script")" bootstrap; then
        echo "Unexpected success for $1" >&2
        exit 1
    fi
}

expect_refusal "missing standby.signal"
touch "$PGDATA/standby.signal"
sh -ec "$(cat "$script")" bootstrap
echo 15 > "$PGDATA/PG_VERSION"
expect_refusal "different major version"
echo 16 > "$PGDATA/PG_VERSION"
echo "primary_conninfo = 'host=old'" > "$PGDATA/postgresql.auto.conf"
expect_refusal "stale upstream"
