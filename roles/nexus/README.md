# Nexus Repository 3 proxies

## Ubuntu APT and Docker

Run only the Ubuntu tasks against a running Nexus server with
`nexus_admin_password` supplied by private inventory or Vault.

```sh
ansible-playbook -i inventory.yml nexus.yml --limit nexus_server --tags ubuntu
```

The role selects entries named `ubuntu`, `ubuntu-security` and `ubuntu-docker`
from `nexus_repositories`. An inventory list replaces the defaults. Include
each desired proxy in that list. Blob stores and cleanup policies must
already exist. The role creates missing proxies and checks existing ones
for online status, upstream URL and blob store without modifying them.

Example client URLs for Ubuntu 24.04 on amd64

| Repository | URL | Suites |
| --- | --- | --- |
| Ubuntu | `https://nexus.example.org/repository/ubuntu/` | noble, noble-updates, noble-backports |
| Security | `https://nexus.example.org/repository/ubuntu-security/` | noble-security |
| Docker | `https://nexus.example.org/repository/ubuntu-docker/` | noble (stable component) |

Keep the Ubuntu and Docker signing keys configured on clients.

## Alpine APK

This role manages one raw proxy on a running Nexus server. Nexus downloads
indexes and packages on demand. A cold cache requires upstream connectivity.
The default content lifetime is 15 minutes because raw repositories also
treat APKINDEX.tar.gz as content. Missing paths are cached for one minute.

Set `nexus_admin_password` in Ansible Vault or private inventory. The role
calls the API from the managed host using loopback by default. Use HTTPS
for a remote API. See [defaults](defaults/main.yml) for variable names.
The blob store and any selected cleanup policies must already exist.
Use a dedicated repository name. The role manages the settings of an
existing raw proxy with that name, including its upstream and cleanup policies.
It refuses to change the blob store.

Run from the repository root with a single target selected.

```sh
ansible-playbook -i inventory.yml nexus.yml --limit nexus_server --tags alpine
```

On Alpine, replace the example hostname with your Nexus hostname. This
preserves the release and enabled repositories in the standard Alpine file.

```sh
sed -i 's|https://dl-cdn.alpinelinux.org/alpine/|https://nexus.example.org/repository/alpine/|g' /etc/apk/repositories
apk update
```

Clients need read access to the repository. This role leaves Nexus access
controls and client package signature verification unchanged.
