# Open WebUI

Deploy a browser chat interface for an OpenAI-compatible inference API,
including the CPU and GPU modes of the [Nemotron role](../nemotron/README.md).
The role uses Docker Compose, a versioned Open WebUI image, persistent local
storage and health checks. It installs the UI independently from the model.

Prepare a Linux server with SSH, sudo, Python 3, Docker Engine and Docker
Compose v2 supporting `up --wait`. Install the controller collection using
`ansible-galaxy collection install community.docker`. No GPU is needed by
this role. For light chat, budget an additional 2 CPU cores, 4 GB RAM and
10 GB storage, above the model server's needs. Document processing and
uploads can increase these requirements.

Create `inventories/openwebui.ini`, replacing the address and SSH user.

```ini
[openwebui]
ai01 ansible_host=192.0.2.10 ansible_user=ubuntu
```

The role copies [compose.yml](files/compose.yml) and renders [the environment
template](templates/.env.j2) as a root-only `.env` in `openwebui_dir`.

Deploy from the repository root.

```bash
ansible-playbook -i inventories/openwebui.ini playbook.yml --ask-vault-pass --tags openwebui --check
ansible-playbook -i inventories/openwebui.ini playbook.yml --ask-vault-pass --tags openwebui
```

The default backend is `http://nemotron:8000/v1`. Deploy Nemotron first
on the same server, in either CPU or GPU mode. Both Compose projects join
the external Docker bridge network `nemotron`, so the UI resolves the
backend by service name. Either role creates this network before startup;
it remains after `docker compose down` so stopping one project does not
remove the other's network. The UI listens on port 8080 inside its container
and publishes it at `http://127.0.0.1:3000`. Open a tunnel from your workstation and visit
`http://localhost:3000` in your browser.

```bash
ssh -N -L 3000:127.0.0.1:3000 ubuntu@192.0.2.10
```

Create the first account, which becomes the administrator. Select
`nemotron-3-nano-4b` for CPU or `nemotron-3.5-super-vl` for GPU and send
a message. After creating the administrator, set
`openwebui_enable_signup: false` in inventory variables and rerun the role.
Authentication stays enabled. Keep the service local during initial setup.

For a combined deployment, list both groups in one inventory, then
run the tagged plays in order.

```ini
[nemotron]
ai01 ansible_host=192.0.2.10 ansible_user=ubuntu nemotron_device=cpu

[openwebui]
ai01
```

```bash
ansible-playbook -i inventories/ai.ini playbook.yml --ask-vault-pass --tags nemotron --limit nemotron
ansible-playbook -i inventories/ai.ini playbook.yml --ask-vault-pass --tags openwebui
```

For GPU change `nemotron_device` to `gpu`. Alternatively, use both roles
in your own play with `roles: [nemotron, openwebui]`.
The UI uses Nemotron's container port 8000, independently of `nemotron_port`
on the host. For a custom network, set `nemotron_network_name` and
`openwebui_network_name` to the same value in inventory. The latter defaults
to `nemotron_network_name` when available, otherwise `nemotron`.
When migrating an existing deployment, rerun both roles in the order above.
Remove any old inventory override pointing `openwebui_api_base_url` at
`127.0.0.1`; loopback inside the UI container refers to the UI itself.

[Defaults](defaults/main.yml) include the following settings.

| Variable | Default | Purpose |
|---|---|---|
| `openwebui_image` | `ghcr.io/open-webui/open-webui:v0.14.0` | Container version, also accepts a digest |
| `openwebui_dir` | `/opt/openwebui` | Compose and environment file location |
| `openwebui_restart_policy` | `unless-stopped` | Container restart policy |
| `openwebui_port` | `3000` | UI port |
| `openwebui_bind_host` | `127.0.0.1` | Set `0.0.0.0` for direct network access |
| `openwebui_network_name` | `nemotron` | Shared external Docker bridge network |
| `openwebui_api_base_url` | `http://nemotron:8000/v1` | One inference endpoint |
| `openwebui_api_key` | `unused` | Placeholder for local Nemotron, or real backend key |
| `openwebui_enable_signup` | `true` | Allow account registration |
| `openwebui_persistent_config` | `false` | Whether settings saved in the UI override inventory after restart |
| `openwebui_startup_timeout` | `600` | Startup wait in seconds |

Inventory controls the connection settings by default. UI changes can be
lost on restart unless `openwebui_persistent_config` is enabled. Store real
API keys with Ansible Vault. For a remote model, set a reachable
`openwebui_api_base_url` ending in `/v1`. Our Nemotron role binds its API
to loopback, so a separate UI server also requires a private proxy or tunnel.
For shared access, place the UI behind an HTTPS reverse proxy with
WebSocket support. The published UI port defaults to host loopback.

Accounts, chats, uploads and the generated signing key persist in the named
Docker volume `openwebui-data`, mounted at `/app/backend/data`. Compose
creates it automatically. The signing key is generated once and reused from
`/app/backend/data/.webui_secret_key`. Back up the entire volume while the
service is stopped, along with `compose.yml` and `.env`. Preserve the key
when restoring. These files contain private user data. Normal `docker compose
down` preserves the volume; `down --volumes` deletes it.

For an existing deployment using `/opt/openwebui/data`, migrate before
redeploying the updated role. Run on the Docker host with the old UI stopped
and a new, empty destination volume (adjust the source path for a custom
`openwebui_dir`):

```bash
sudo docker compose -p openwebui -f /opt/openwebui/compose.yml down
sudo docker volume create openwebui-data
sudo docker run --rm --mount type=bind,src=/opt/openwebui/data,dst=/source,readonly --mount type=volume,src=openwebui-data,dst=/target alpine:3.22 sh -c 'cp -a /source/. /target/'
```

Then rerun the OpenWebUI role and verify the existing accounts and chats.
Keep the old directory until verification is complete. A fresh installation
needs no migration; the role does not automatically copy existing bind data.

Example volume backup using the default configuration directory, while the
UI is stopped:

```bash
sudo docker run --rm --mount type=volume,src=openwebui-data,dst=/data,readonly --mount type=bind,src=/opt/openwebui,dst=/backup alpine:3.22 tar czf /backup/openwebui-data.tar.gz -C /data .
sudo chmod 600 /opt/openwebui/openwebui-data.tar.gz
```

Inspect and stop the service with

```bash
sudo docker compose -p openwebui -f /opt/openwebui/compose.yml logs --tail 100
sudo docker compose -p openwebui -f /opt/openwebui/compose.yml down
```

Rerun the playbook to restart. For upgrades, back up data, change the image
version and rerun. Database migrations may prevent downgrades without
restoring the backup.

If models are missing, check the backend from inside the UI container:

```bash
sudo docker compose -p openwebui -f /opt/openwebui/compose.yml exec openwebui python3 -c "import urllib.request; print(urllib.request.urlopen('http://nemotron:8000/v1/models', timeout=10).read().decode())"
```

Inspect container logs as well. The deployment health check
checks the UI itself. Chat requires a healthy inference backend.

Validate rendering without a running Docker daemon using

```bash
ansible-playbook -i localhost, roles/openwebui/tests/render.yml
```

Upstream references include the
[installation guide](https://docs.openwebui.com/getting-started/quick-start/),
[configuration reference](https://docs.openwebui.com/reference/env-configuration/)
and [release notes](https://github.com/open-webui/open-webui/releases/tag/v0.14.0).
