# Anansi

<p align="center">
  <img src="./images/anansi-logo.png" alt="Anansi logo" title="Anansi" height="300" />
</p>

<p align="center"><em>Many hands, One mind.</em></p>

Anansi is a collection of reusable Ansible roles for automating everyday
DevOps and infrastructure tasks. The repository includes roles for system
configuration, containerized services, databases, Kubernetes tooling,
networking, observability, and collaboration platforms.

## Role catalog

Role names below match the paths under `roles/`, including capitalization and
nested directories. Links point to the role directories, where you can review
tasks, defaults, templates, Compose files, and any role-specific README.
Some READMEs are placeholders; use the implementation as the source of truth.

### Host setup and security

| Role | Purpose |
| --- | --- |
| [`setup/server-setup`](roles/setup/server-setup/) | Bootstrap Debian/Ubuntu servers: packages, administrator accounts, resolver settings, time synchronization, and persistent journals. |
| [`setup/system-setup`](roles/setup/system-setup/) | Configure a Debian system with user settings, development tools, applications, and shell configuration. |
| [`linux-hardening`](roles/linux-hardening/) | Apply configurable Linux, SSH, audit, account, and iptables controls on Debian/Ubuntu. |
| [`proxmox-hardening`](roles/proxmox-hardening/) | Opt-in hardening and reporting for standalone Proxmox VE 9 hosts; validates the host before applying selected controls. |
| [`docker`](roles/docker/) | Install and configure Docker on Debian/Ubuntu, with optional DNS and Xray setup during installation. |
| [`iptables`](roles/iptables/) | Render and restore host IPv4 firewall rules. |

### Kubernetes tooling and local clusters

| Role | Purpose |
| --- | --- |
| [`kubectl`](roles/kubectl/) | Install kubectl, shell integration, and optional tools such as Krew, kubecolor, fzf, kail, and kube-shell. |
| [`kind`](roles/kind/) | Install Kind and render its cluster configuration; cluster creation is opt-in. |
| [`minikube`](roles/minikube/) | Install and configure Minikube, with optional cluster creation. |
| [`k3d`](roles/k3d/) | Install K3d and configure a K3s-in-Docker cluster; creates the cluster by default. |

Container providers and drivers must be available before creating clusters;
review each role's requirements and creation switches.

### Networking and web services

| Role | Purpose |
| --- | --- |
| [`traefik`](roles/traefik/) | Deploy a containerized Traefik reverse proxy and its Docker networks. |
| [`nginx-docker`](roles/nginx-docker/) | Deploy Nginx with templated configuration and Certbot certificate provisioning. |
| [`3x-ui`](roles/3x-ui/) | Deploy the 3x-ui Xray management panel with Docker Compose and host networking. |
| [`mikrotik/l2tp-server`](roles/mikrotik/l2tp-server/) | Configure RouterOS L2TP/IPsec, an address pool, PPP profile, and user through the controller-side RouterOS API. |
| [`python-docker`](roles/python-docker/) | Serve a templated HTML page using Python's HTTP server in a Docker container. |

### Storage and databases

| Role | Purpose |
| --- | --- |
| [`minio`](roles/minio/) | Deploy and configure MinIO object storage. |
| [`nexus`](roles/nexus/) | Configure an Alpine APK pull-through cache on an existing Nexus Repository server. |
| [`rustFS`](roles/rustFS/) | Deploy RustFS object storage, proxy configuration, and initialization tasks. |
| [`garage`](roles/garage/) | Deploy a single-node Garage S3 store and initialize its layout, buckets, and access keys. |
| [`mysql-docker`](roles/mysql-docker/) | Run MySQL in Docker with custom configuration and persistent directories. |
| [`postgres-master`](roles/postgres-master/) | Deploy a PostgreSQL primary with replication configuration and WAL archiving. |
| [`postgres-slave`](roles/postgres-slave/) | Bootstrap a PostgreSQL standby from the primary and configure streaming replication. |
| [`pgbouncer`](roles/pgbouncer/) | Pool application connections to PostgreSQL with PgBouncer and SCRAM authentication. |

### Collaboration and development platforms

| Role | Purpose |
| --- | --- |
| [`gitlab/gitlab-omnibus`](roles/gitlab/gitlab-omnibus/) | Deploy containerized GitLab Omnibus with backup tasks and scheduling. |
| [`gitlab/gitlab-runner`](roles/gitlab/gitlab-runner/) | Deploy and configure a containerized GitLab Runner. |
| [`confluence`](roles/confluence/) | Deploy Confluence and supporting services, wait for health, and configure backup synchronization. |
| [`jira`](roles/jira/) | Deploy Jira with PostgreSQL and backups, with optional remote backup synchronization. |
| [`mattermost`](roles/mattermost/) | Deploy Mattermost and PostgreSQL with Docker Compose. |
| [`jitsi`](roles/jitsi/) | Deploy the Jitsi video conferencing stack. |
| [`netbox`](roles/netbox/) | Deploy NetBox from the upstream netbox-docker release branch. |
| [`vaultwarden`](roles/vaultwarden/) | Deploy a Bitwarden-compatible password manager with PostgreSQL and scheduled backups. |

Confluence and Jira require you to complete application setup and supply your
own Atlassian license after deployment.

### Observability and load testing

| Role | Purpose |
| --- | --- |
| [`elk/elasticsearch`](roles/elk/elasticsearch/) | Deploy and configure Elasticsearch. |
| [`elk/kibana`](roles/elk/kibana/) | Deploy and configure Kibana. |
| [`elk/logstash`](roles/elk/logstash/) | Deploy and configure Logstash. |
| [`elk/fleet`](roles/elk/fleet/) | Deploy an Elastic Fleet Server. |
| [`elk/agent`](roles/elk/agent/) | Deploy an Elastic Agent enrolled into Fleet. |
| [`observability/influxDB`](roles/observability/influxDB/) | Deploy and configure InfluxDB with Docker Compose. |
| [`observability/telegraf-docker`](roles/observability/telegraf-docker/) | Deploy a containerized Telegraf metrics collector. |
| [`observability/homer`](roles/observability/homer/) | Deploy HOMER/Heplify SIP capture infrastructure and a capture agent. |
| [`k6-runner`](roles/k6-runner/) | Deploy a self-hosted k6 runner with an authenticated web UI and dashboard proxy. |

[`mcp-prometheus`](roles/mcp-prometheus/) contains MCP server files, but its
Ansible task entry point is currently empty; including the role does not
deploy a Prometheus MCP service.

### AI services

| Role | Purpose |
| --- | --- |
| [`nemotron`](roles/nemotron/) | Serve NVIDIA Nemotron through an OpenAI-compatible API using llama.cpp on CPU or vLLM on NVIDIA GPUs. |
| [`openwebui`](roles/openwebui/) | Deploy Open WebUI for Nemotron or other OpenAI-compatible APIs. |

Choose the Nemotron device mode and review its hardware requirements before
deployment. GPU mode requires a working NVIDIA driver and Container Toolkit.

### Download utility

[`download-unarchive`](roles/download-unarchive/) is a self-contained Ansible
project with its own [`site.yaml`](roles/download-unarchive/site.yaml), inventory,
and nested `common` role for downloading and extracting an archive. It is not
a top-level role that can be included as `download-unarchive`.

Deploy the [self-hosted k6 runner](roles/k6-runner/README.md) with the dedicated
[k6-runner.yml](k6-runner.yml) playbook.

## Requirements

- Ansible and the selected role's collections on the control machine. Server
  bootstrap requires Ansible Core 2.19 or newer; check role documentation for
  additional requirements.
- SSH access, Python 3, and privilege escalation on Linux targets where needed.
  The MikroTik role instead uses a controller-side API connection.
- A supported target OS and architecture for the selected role. Many host and
  Kubernetes tooling roles target Debian/Ubuntu; support varies by role.
- Docker Engine and the Compose plugin for containerized services. Most service
  roles check these prerequisites rather than installing them.
- Role-specific network access, DNS, certificates, storage, and credentials.

Install dependencies for the roles you select, for example:

```bash
# Containerized services
ansible-galaxy collection install community.docker

# Server bootstrap or Linux hardening: use the matching requirements file
ansible-galaxy collection install -r roles/setup/server-setup/requirements.yml
ansible-galaxy collection install -r roles/linux-hardening/requirements.yml

# MikroTik API automation
ansible-galaxy collection install -r roles/mikrotik/l2tp-server/requirements.yml
python3 -m pip install -r roles/mikrotik/l2tp-server/requirements.txt
```

The [k6 runner documentation](roles/k6-runner/README.md) specifies its additional
Compose, Buildx, collection, and password-verifier requirements.

## Usage

Run commands from the repository root. Start with a focused playbook containing
only the roles needed for your target.

Create `inventory.ini` with your own host address and SSH user:

```ini
[workstations]
workstation01 ansible_host=192.0.2.10 ansible_user=debian
```

Save this as `kubectl.yml` in the repository root:

```yaml
---
- name: Configure Kubernetes tools
  hosts: workstations
  become: true
  roles:
    - role: kubectl
      kubectl_target_users:
        - debian
```

Inspect the playbook and its target hosts, then run it:

```bash
ansible-playbook -i inventory.ini kubectl.yml --syntax-check
ansible-playbook -i inventory.ini kubectl.yml --list-hosts --list-tasks
ansible-playbook -i inventory.ini kubectl.yml --limit workstation01
```

Add `--ask-become-pass` if sudo requires a password. For roles that support it,
use `--check --diff` to preview changes; check mode does not verify a live
deployment and may not cover every task.

For nested roles, use their full path, such as `gitlab/gitlab-runner` or
`observability/influxDB`. Review `defaults/main.yml` or `defaults/main.yaml`,
`vars/`, and service templates before setting overrides in your own
`group_vars` or `host_vars`. Several roles use shared names such as `service_dir`
and `docker_networks`; scope those values to the intended role or deployment.

### Using the root playbook

[`playbook.yml`](playbook.yml) is a collection of service and host-configuration
plays, all targeting `all`. Running it without selection attempts unrelated
services and hardening on every selected host. It includes only a subset of
the available roles.

Preview a selected role before executing it, for example:

```bash
ansible-playbook -i inventory.ini playbook.yml --tags kubectl --limit workstation01 --list-tasks
ansible-playbook -i inventory.ini playbook.yml --tags kubectl --limit workstation01
```

Tags select matching tasks across plays; task tags can overlap between roles.
Use a focused playbook when you need isolation. In particular, keep Proxmox
hardening in a separate playbook containing only `proxmox-hardening`, and review
its [example variables](roles/proxmox-hardening/examples/standalone.yml) first.
The generic Linux hardening role has enabled controls by default.

Some role READMEs refer to standalone root playbooks such as `k6-runner.yml`,
`server-setup.yml`, or `proxmox-hardening.yml`. These files are absent from this
checkout. Create a focused playbook using the corresponding role and the
role's documented inventory group and variables before following those commands.

## Repository layout

```text
.
├── README.md          # Role catalog and usage
├── playbook.yml       # Multi-service example playbook targeting all hosts
├── roles/             # Roles, including nested groups and a download utility project
├── inventories/       # Environment inventories with group_vars and host_vars
├── docs/              # Architecture diagrams
├── images/            # Project assets
└── LICENSE            # MIT license
```

## Configuration and secrets

Keep passwords, private keys, API tokens, and private inventory data out of
Git. Use Ansible Vault or your secret-management system, and replace example
values before deploying. Review generated Compose files, published ports,
Docker networks, TLS settings, and backup destinations for your environment.
With encrypted variables, supply `--ask-vault-pass` or a configured Vault ID.
Avoid sharing `--diff` output containing secrets.

Host setup and hardening can change accounts, SSH access, routing, and firewall
policy. Review the selected controls and retain independent console access
before applying those roles to a remote host.

## License

Anansi is released under the [MIT License](LICENSE).
