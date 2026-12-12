# Serve NVIDIA Nemotron on CPU or GPU

Set `nemotron_device` to `cpu` or `gpu` per Linux host. The default is
`gpu`. The two modes serve **different models** through the same local
OpenAI-compatible API. Choose CPU for text chat on a smaller machine and
GPU for the larger vision-language model. There is no automatic fallback.

## Hardware and software requirements

| | CPU | NVIDIA GPU |
|---|---|---|
| Model | [Nemotron 3 Nano 4B Q4_K_M](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF) | [Nemotron 3.5 Super VL 120B BF16](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16) |
| Server | [llama.cpp](https://github.com/ggml-org/llama.cpp/blob/master/docs/docker.md) | vLLM 0.32.0 |
| Suggested starting host | 4 modern CPU cores, 8 GB RAM, 16 GB preferred | NVIDIA's reference setup uses 4 H100 GPUs with 80 GB VRAM each. Plan for 16 CPU cores and 256 GB host RAM. |
| Free storage to budget | 10 GB for the 2.84 GB GGUF, temporary files and image | 350 GB on Docker storage for roughly 240 GB of weights, image and caches |
| GPU software | None | Compatible NVIDIA driver, working `nvidia-smi` and [NVIDIA Container Toolkit configured for Docker](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) |
| API model ID | `nemotron-3-nano-4b` | `nemotron-3.5-super-vl` |

These are planning estimates. Actual memory use depends on context size,
concurrency and input media. The GPU check counts devices only. Reducing
`nemotron_gpu_count` alone does not make the weights smaller.

For either mode, prepare the following before running the role.

- **Controller** with Ansible and the Docker collection. Run
  `ansible-galaxy collection install community.docker`.
- **Target** with SSH, sudo, Python 3, Docker Engine and Compose v2 with
  `up --wait` support. Verify with `sudo docker info` and `sudo docker compose version`.
- **Downloads** require HTTPS access to Hugging Face and its file storage,
  plus GHCR for CPU or Docker Hub for GPU. Check the model license before use.
  GPU mode enables `--trust-remote-code`, so review the
  [pinned code](https://huggingface.co/nvidia/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-BF16/tree/fb0ee0bc6b3f70342afd8d84cb80dbadbaa8a1fe).

## Deploy from the repository root

Create `inventories/nemotron.ini`. Keep only the hosts you have and replace
the example addresses and SSH user.

```ini
[nemotron]
cpu01 ansible_host=192.0.2.10 ansible_user=ubuntu nemotron_device=cpu
gpu01 ansible_host=192.0.2.11 ansible_user=ubuntu nemotron_device=gpu
```

Use the `nemotron` tag in [playbook.yml](../../playbook.yml) and limit the target hosts.
The role copies [GPU Compose](files/compose.yml) or [CPU Compose](files/compose.cpu.yml)
to `compose.yml` and renders [the environment template](templates/.env.j2)
as a root-only `.env` beside it. Both modes use `nemotron_restart_policy`
(default `unless-stopped`).
Check mode skips downloads, startup and API verification.

Both modes join the external Docker bridge network `nemotron`, created
by the role before startup. Set `nemotron_network_name` to override its name.
OpenWebUI on the same network connects to `http://nemotron:8000/v1` using
Docker DNS. Host API access stays on loopback at `nemotron_port` (default 8000).
The shared network remains after `docker compose down` so other attached
services can continue running.

Both Compose files enforce `nemotron_cpus` and `nemotron_memory_limit`.
Defaults are 4 CPUs and `8g` RAM for CPU mode, or 16 CPUs and `256g` RAM
for GPU mode. Override these in host variables to fit the machine and leave
RAM for the OS and other services, for example:

```yaml
nemotron_cpus: 4
nemotron_memory_limit: 6g
```

The memory limit caps host RAM. GPU memory use is configured separately
through `--gpu-memory-utilization` in `nemotron_vllm_args`.

### CPU

```bash
ansible-playbook -i inventories/nemotron.ini playbook.yml --ask-vault-pass --tags nemotron --limit cpu01 --check
ansible-playbook -i inventories/nemotron.ini playbook.yml --ask-vault-pass --tags nemotron --limit cpu01
```

Ansible verifies the [GGUF SHA-256](https://huggingface.co/nvidia/NVIDIA-Nemotron-3-Nano-4B-GGUF/blob/main/NVIDIA-Nemotron3-Nano-4B-Q4_K_M.gguf)
and mounts the file from `/opt/nemotron` read-only. llama.cpp uses four
threads, one request slot, a 4096-token context and zero GPU layers.
Tune `nemotron_cpu_threads` and `nemotron_cpu_context` for the host.
For a different public GGUF, set `nemotron_cpu_model_url`,
`nemotron_cpu_sha256` and `nemotron_served_name`. The CPU image uses the
upstream `server` tag. Set `nemotron_cpu_image` to a digest for repeatable builds.

### GPU

On the target, run `nvidia-smi` and verify Docker can see the same GPUs
with `sudo docker run --rm --gpus all ubuntu:24.04 nvidia-smi`.
Then run on the controller

```bash
ansible-playbook -i inventories/nemotron.ini playbook.yml --ask-vault-pass --tags nemotron --limit gpu01 --check
ansible-playbook -i inventories/nemotron.ini playbook.yml --ask-vault-pass --tags nemotron --limit gpu01
```

vLLM downloads weights into a persistent Docker volume. The GPU count
sets both the container reservation and tensor parallelism. When changing
checkpoints, review `nemotron_model`, `nemotron_revision`, `nemotron_image`,
`nemotron_served_name` and `nemotron_vllm_args` together. If needed, store
`nemotron_hf_token` in Ansible Vault. Docker administrators can read it
in the container environment and root can read it in `.env`.

## Test inference

Run on the target. Select the model ID for the deployed mode.

```bash
curl -fsS http://127.0.0.1:8000/v1/models

MODEL=nemotron-3-nano-4b
# For GPU use MODEL=nemotron-3.5-super-vl
curl -fsS http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"What is 2 plus 2?\"}],\"max_tokens\":256}"
```

The API binds to host loopback and has no authentication. To access it
from your workstation, open an SSH tunnel such as
`ssh -N -L 8000:127.0.0.1:8000 ubuntu@192.0.2.10`. Keep the tunnel open
and run the same requests locally.

## Operations and troubleshooting

- To switch modes, edit the host's `nemotron_device` and rerun the playbook.
  Compose replaces the service, briefly interrupting requests. Previously
  downloaded files and volumes remain on disk. Update client model IDs.
- The role waits for health and checks the advertised model ID. For slow
  GPU downloads increase `nemotron_startup_timeout` from 3600 seconds.
  Change `nemotron_port` to move the host port. See [all defaults](defaults/main.yml).
- Inspect startup with `sudo docker compose -p nemotron -f /opt/nemotron/compose.yml logs --tail 100`.
  Check disk space with `df -h`, host memory with `free -h` and GPU memory with
  `nvidia-smi`. For a CPU checksum failure verify the URL and published hash.
- Stop with `sudo docker compose -p nemotron -f /opt/nemotron/compose.yml down`.
  Rerun the playbook to start it again.
- Validate both Compose configurations on the controller without downloading
  weights using `ansible-playbook -i localhost, roles/nemotron/tests/render.yml`.
