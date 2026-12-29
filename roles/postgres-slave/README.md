<p><img src="./postgresql-logo.svg" alt="postgres logo" title="postgres" align="right" height="60" /></p>

# PostgreSQL streaming standby

Deploys a read-only PostgreSQL 16 standby and postgres-exporter. Use the same
Debian-based PostgreSQL major version as the [primary](../postgres-master/),
UID/GID 999, Docker Engine, Compose with `--wait` and `community.docker`.

## Inventory

Deploy the primary first. Its HBA rules must allow replication from this
standby's actual source address. Provision a separate physical slot for
each standby. The primary role creates `slave_slot` on first initialization.
The exporter login needs `pg_monitor` and access to the configured database.

```yaml
primary_ip: 192.0.2.10
postgres_master_port: 5432
standby_ip: 192.0.2.11
app_network: 192.0.2.0/28
postgres_exporter_bind_ip: 192.0.2.11
replication_slot: slave_slot
postgres_replication_password: "{{ vault_postgres_replication_password }}"
postgres_exporter_password: "{{ vault_postgres_exporter_password }}"

postgres_slave_conf:
  max_connections: 150
  work_mem: 16MB
  log_connections: false
```

Replace the example addresses. Store distinct single-line passwords in
private inventory or Vault. Match the primary's `postgres_replication_user`,
`postgres_exporter_user`, passwords and `postgres_master_db`. The backup
inherits database users, so the role needs no superuser password.
The old `postgres_slave_user` and `postgres_slave_password` have no effect.

Set `postgres_master_ip` to override `primary_ip` for both backup and
streaming. Use a host or DNS name reachable from the container. Loopback
inside the container points to itself. For a TLS-only primary set
`postgres_replication_sslmode: require`. The standby's own `enable_ssl`
requires a certificate and private key provisioned separately.

Both published ports bind to loopback by default. Use a local host IPv4
address for `standby_ip` and restrict access to the unauthenticated metrics
port (9187). The host port `postgres_slave_port` is independent of
`postgres_slave_conf.port`, used by PostgreSQL, the exporter and health checks.

## Configuration and deployment

The [defaults](defaults/main.yml) accept individual overrides via
`postgres_slave_conf`. Use numbers, booleans or single-line strings.
Keep secrets out of this mapping. The role manages `hot_standby`,
`primary_conninfo`, `primary_slot_name` and the data directory.
Match primary settings that constrain recovery, including
`max_connections`, `max_worker_processes` and `max_wal_senders`.
The local `./wal_archive` only supports archive recovery if you arrange
for the primary's WAL files to be available there.

Save this play in the repository root as `standby.yml` and target only
the standby host.

```yaml
- name: Deploy PostgreSQL standby
  hosts: postgres-slave
  become: true
  roles:
    - postgres-slave
```

```sh
ansible-playbook -i inventories/production/hosts.yml standby.yml
ansible-playbook -i inventories/production/hosts.yml standby.yml --tags healthcheck
```

Run the full role to apply changes. Compose recreates PostgreSQL when
the configuration or HBA rules change, interrupting reads. The health
checks require a streaming WAL receiver on the configured slot and
`pg_up 1` from the exporter. Replication lag is a separate metric.

## Storage and upgrades

The role seeds an empty Compose volume (normally `postgres-slave_pgdata`)
with `pg_basebackup` using the existing slot, then creates `standby.signal`.
It reuses an existing compatible standby. Keep the project name stable.
Never run `docker compose down -v` against a database you need to retain.

If the old `./pgdata/PG_VERSION` exists, deployment stops. Verify the node
is still a standby, stop it and back up the directory. Either migrate it
offline into the named volume preserving ownership and permissions, or
plan a fresh base backup from the primary. Move the old directory aside
before rerunning. For migrated data, remove any old `primary_conninfo`
and `primary_slot_name` entries from `postgresql.auto.conf` while stopped.
They override the managed configuration. Check slot availability and
free space on the primary before a new backup.

Run the local template and Compose tests without a Docker daemon with

```sh
ansible-playbook -i localhost, roles/postgres-slave/tests/render.yml
sh roles/postgres-slave/tests/bootstrap.sh
```
