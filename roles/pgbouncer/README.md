# PgBouncer

[Run the standalone playbook](../../pgbouncer.yml) to pool connections to one
PostgreSQL database. The role leaves database roles, grants, replication and
PostgreSQL configuration untouched.

## Before deployment

Install Docker Engine, Compose v2 with wait support and the community.docker
collection. Make sure the deployment user can pull dhi.io/pgbouncer:1.26.1
and postgres:16, or configure equivalent images in [defaults](defaults/main.yml)
via inventory. The pool runs as UID/GID 65532 and needs the pgbouncer binary
on PATH. The temporary client image supplies psql.

Create a private inventory such as inventories/pgbouncer.yml and supply
vault_app_password through Ansible Vault. Use an existing application login
with access to the named database.

```yaml
all:
  children:
    pgbouncer:
      hosts:
        db01:
          ansible_host: 192.0.2.10
          pgbouncer_database: appdb
          pgbouncer_users:
            appuser: "{{ vault_app_password }}"
```

By default the pool connects to postgres-master:5432 over the first
docker_networks entry (prinet by default). For the [primary role](../postgres-master/),
check that app_network allows the pool's source address in pg_hba.conf.
Use `docker network inspect prinet` to check the actual subnet. The default
primary rule for 10.0.0.0/24 may reject the bridge address. For a remote
database set pgbouncer_backend_host and pgbouncer_backend_port to its
reachable address and published port. Backend TLS defaults to prefer.
Set pgbouncer_server_tls_sslmode to require when encryption is mandatory.

## Deploy

```sh
ansible-playbook -i inventories/pgbouncer.yml pgbouncer.yml --limit db01 --ask-vault-pass
```

The role runs SELECT 1 through the pool with the first configured login.
For troubleshooting, check `docker logs pgbouncer` and the PostgreSQL logs.
Connect from the host with `psql -h 127.0.0.1 -p 6432 -U appuser -d appdb`.
Containers on the private network can reach pgbouncer:6432 directly.
Client connections use SCRAM without TLS. Keep access on trusted networks.

Session pooling preserves session state. Set pgbouncer_pool_mode to
transaction only for compatible applications. Defaults allow 500 clients,
20 server connections per user/database pool and 80 total for the database.
Leave room in PostgreSQL for other clients and maintenance.

The role writes plaintext passwords to /opt/services/pgbouncer/config/userlist.txt
with mode 0640 and group 65532. Protect host backups accordingly. Updating
the credentials or INI recreates the pool and interrupts connected clients.

## Local smoke test

Run from the repository root with local sudo and free loopback port 26432.

```sh
ansible-playbook -i localhost, roles/pgbouncer/tests/smoke.yml
```

This starts a temporary database and pool, exercises transaction pooling
twice with a quoted password, checks configuration stability and removes
the test containers, bridge and files.
