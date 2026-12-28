<p><img src="./postgresql-logo.svg" alt="postgres logo" title="postgres" align="right" height="60" /></p>

# PostgreSQL primary

Deploys PostgreSQL 16 and postgres-exporter with Docker Compose. Use the
Debian-based image with PostgreSQL UID/GID 999, Docker Engine, Compose v2
with `--wait` support, and the `community.docker` Ansible collection.

## Inventory

Supply three distinct, nonempty single-line passwords through private
inventory or Ansible Vault. The following example assumes the `vault_*`
variables are defined in encrypted inventory.

```yaml
postgres_master_password: "{{ vault_postgres_master_password }}"
postgres_replication_password: "{{ vault_postgres_replication_password }}"
postgres_exporter_password: "{{ vault_postgres_exporter_password }}"

primary_ip: 192.0.2.10
standby_ip: 192.0.2.11
app_network: 192.0.2.0/28
postgres_exporter_bind_ip: 192.0.2.10
```

Replace the example addresses before deployment. Both published ports default
to host loopback. Set `primary_ip` to a host IPv4 address reachable by clients
and the standby. Set `postgres_exporter_bind_ip` to a monitoring interface
for remote scrapes and restrict access to TCP 9187. The metrics endpoint
has no authentication. The internal port defaults to 5432.
`postgres_master_port` controls the published host port. The exporter connects over the first
Docker network using its own login and the configured database.

## PostgreSQL settings

Set `postgres_master_conf` in host or group variables. The role merges these
entries over [the defaults](defaults/main.yml). Existing variables such as
`work_mem` still apply unless the same setting appears in this mapping.

```yaml
postgres_master_conf:
  shared_buffers: 1GB
  work_mem: 16MB
  max_connections: 150
  log_connections: false
  log_min_duration_statement: 500
  checkpoint_completion_target: 0.9
  shared_preload_libraries: "pg_stat_statements"
```

Use single-line strings, numbers or YAML booleans. The template quotes
strings and renders booleans as `on` or `off`. Use a comma-separated string
for list parameters. Only use parameters supported by your image. Keep
secrets out of this mapping because the generated config is readable
inside the container.

The role uses `port` for the container, health check and exporter, `ssl`
for HBA rules and exporter connections, and `hba_file` for the HBA mount.
Keep loopback and Docker network access available when changing
`listen_addresses`. HBA authentication requires SCRAM passwords.

## Deployment

Use a dedicated play targeting only the primary, with privilege escalation.
For example, save this play in the repository root and use your inventory.

```yaml
- name: Deploy PostgreSQL primary
  hosts: postgres-master
  become: true
  roles:
    - postgres-master
```

Run the full role to apply changes. Compose recreates the primary when
the rendered PostgreSQL or HBA configuration changes, causing downtime.
The role waits for TCP readiness and checks for `pg_up 1` at the exporter.
Use `--tags healthcheck` to repeat the metrics check alone.

## Database storage

Compose creates the named volume `pgdata` using Docker's default storage
location and mounts it at `/var/lib/postgresql/data` for PostgreSQL 16.
With the default project directory, the volume is `postgres-master_pgdata`.
Check its actual path on the Docker host with

```sh
docker volume inspect postgres-master_pgdata --format '{{ .Mountpoint }}'
```

Keep the Compose project name stable to reuse the same volume. Avoid
`docker compose down -v`, which removes the database volume. WAL archives
remain in `./wal_archive`.

If `./pgdata/PG_VERSION` exists, the role stops before replacing Compose.
Back up the cluster and stop PostgreSQL before migrating data to the named
volume. Preserve file ownership and permissions, verify the copy and move
the original directory aside before rerunning the role. Keep the original
until you verify the migrated database.

## Existing installations

- Back up the database before upgrading. Keep the existing data directory,
  major version, login names and credentials. Local socket connections now
  require a password. Update any jobs relying on peer authentication.
- The image runs `init-db/init-replication.sql` only with empty `pgdata`.
  Updating inventory alone cannot rotate database passwords, grant
  `pg_monitor` or change an existing slot. Coordinate such changes with
  the running database and standby. Never clear data to rerun initialization.
- The default slot is `slave_slot`, matching the bundled standby template.
  Align the standby's replication login and password with the primary.
  A custom slot requires the same change on the standby.
- Monitor disk usage for retained WAL and `wal_archive/`. The role does
  not prune archives or configure off-host backups.
- TLS defaults to off. Before enabling it, provision `server.crt` and
  `server.key` in the initialized data directory with appropriate PostgreSQL
  ownership and key mode 0600. The role does not issue certificates.
- The role writes `.env` and bootstrap SQL with mode 0600. Docker operators
  can still inspect container environment variables.

## Offline test

From the repository root, run the following command with Ansible and the
Compose CLI installed. It renders temporary files and checks Compose parsing,
credentials, published ports, HBA rules and slot selection.

```sh
ansible-playbook -i localhost, roles/postgres-master/tests/render.yml
```

## Maintainer

Ali Kalbasi • ali99kalbasi82@gmail.com
