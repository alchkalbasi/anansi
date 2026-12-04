# k6 runner

Deploy this role on one Linux host with Docker Engine, Buildx and Docker Compose v2.18 or newer. Install Ansible and the community.docker collection on the controller. The dedicated playbook targets the `k6_runners` inventory group.

## Deploy

From the repository root, copy the example inventory and edit the host address and SSH user. The example uses loopback listeners and an SSH tunnel.

```sh
ansible-galaxy collection install 'community.docker:>=4.2.0'
mkdir -p inventories/k6
cp -R roles/k6-runner/examples/group_vars roles/k6-runner/examples/hosts.yml inventories/k6/
```

Generate a bcrypt verifier on the controller with Apache's `htpasswd`. Enter the UI password at its prompt. Create the encrypted variables file with Ansible Vault and paste the complete output line as the quoted value of `vault_k6_htpasswd`. The Vault password unlocks deployment secrets and is separate from the UI password.

```sh
htpasswd -nB -C 12 operator
ansible-vault create inventories/k6/group_vars/k6_runners/vault.yml
```

Inside the Vault editor, use this format:

```yaml
vault_k6_htpasswd: 'operator:<paste the bcrypt hash here>'
```

Deploy and open the SSH tunnel:

```sh
ansible-playbook -i inventories/k6/hosts.yml k6-runner.yml --ask-vault-pass
ssh -N -L 8080:127.0.0.1:8080 -L 5665:127.0.0.1:5665 deploy@192.0.2.10
```

Open [the runner UI](http://127.0.0.1:8080), sign in, and click **Choose or drop test files**. Try [smoke.js](examples/smoke.js), or choose your own UTF-8 `.js` files (up to 1 MiB each). The first successful upload is selected automatically. Choose the entry script in **Test script**, then click **Start test**. For flat multi-file tests, upload the entry script and its sibling JavaScript modules together. Existing upload names are protected from replacement. Blank overrides preserve script options. Duration accepts whole units such as `30s` or `1m30s`. The console polls the latest 32 KiB. In **Run history**, choose **View report** on a finished run to explore its saved HTML results inside the dashboard. Close the viewer to return to the same history. **Log** and **Download HTML** save the complete artifacts. Very short runs, failed initialization or an interrupted process can prevent k6 from exporting metrics. In that case the HTML download includes the run outcome and final console output.

The live dashboard opens on its own authenticated port during a run. Close the dashboard tab when finished, since an open subscriber can delay k6's exit. Stop requests send SIGINT and allow 15 seconds for report export before killing a remaining process. [Grafana k6 dashboard documentation](https://grafana.com/docs/k6/latest/results-output/web-dashboard/)

## Choosing the target host

Enter an HTTP or HTTPS origin in **Target host**, for example `https://stage.example.com:8443`. The k6 container must be able to reach it. The runner passes the origin without a trailing slash as `__ENV.BASE_URL` for that run. Use it when building request URLs, for example `http.get(__ENV.BASE_URL + '/health')`. Scripts with hard-coded URLs continue to use those URLs. A blank field leaves the script's usual target in effect.

The example [smoke.js](examples/smoke.js) sends a GET to the selected origin each iteration. With no target configured, it runs its console smoke check.

## Configuration and storage

Set overrides in `inventories/k6/group_vars/k6_runners/main.yml`. See [role defaults](defaults/main.yml) for image pins, the project directory, both host ports and storage paths. For remote browser access, put both listeners behind HTTPS and set `k6_dashboard_url` to the external dashboard origin. Basic authentication requires encrypted transport outside loopback.

Dashboard uploads persist in `k6_uploads_dir` and appear under `uploads/` in the selector. Give dashboard access only to operators trusted to execute test code on the runner. Back up the uploads directory with the run history.

Install trusted, readable top-level `.js` scripts in `k6_scripts_dir`. The runner mounts this directory read-only and excludes symlinks from selection. Scripts may import helper files. Only trusted administrators should have host write access. The non-root runner writes logs, status and reports under `k6_runs_dir/<run-id>/` as UID 10001. Back up this directory and remove old completed run directories during maintenance according to available disk space.

Rerun the same playbook to reconcile the deployment. Source or base image changes select a new runner image tag. Finish active tests before updating. To rotate the password, generate a fresh verifier, use `ansible-vault edit` on the same vault file and rerun the playbook.
