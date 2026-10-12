# Kubernetes homelab

A private personal homelab, starting with single-node GitOps delivery, restart recovery and manual disk-loss recovery. Read [CONTEXT.md](CONTEXT.md) for the glossary. Runtime demonstrations have **not** been executed on this Windows workstation; record your results with [the runbook](docs/demo.md).

## Personal homelab plans

See [ROADMAP.md](ROADMAP.md) for staged additions and acceptance criteria. Keep private configuration, credentials, CA keys, backups and personal data outside tracked files. The local read-only Git daemon below serves the current lab; publishing this repository privately does not change Argo CD authentication or its source automatically.

## Architecture

```mermaid
flowchart LR
  Client[Trusted lab client] -->|HTTPS notebook.lab.test| Traefik
  Git[Read-only local Git daemon] -->|Helm chart| Argo[Argo CD]
  Argo --> App[Notebook Deployment]
  Traefik --> App
  CA[Local CA Secret] --> CM[cert-manager]
  CM --> TLS[Ingress TLS Secret]
  TLS --> Traefik
  App --> PVC[local-path PVC on node disk]
  PVC --> Backup[Off-node backup archive]
  CA --> Backup
  Git --> Backup
  subgraph Linux node / k3s
    Traefik
    Argo
    CM
    CA
    TLS
    App
    PVC
  end
```

## Prerequisites

Use a dedicated Ubuntu 24.04 Linux VM or spare machine, 4 CPU, 8 GiB RAM, 30 GiB disk, stable LAN IPv4 and internet access. VM network must allow the client to reach its IP and pods to reach that same IP. Install `curl`, `git`, `openssl`, `python3`, `tar` and a Helm 3 CLI using [official Helm installation instructions](https://helm.sh/docs/intro/install/). Commands below run **on the Linux node**, from this repository. No Docker engine is required. Keep this lab on a trusted private LAN; no router port forwarding. The sample app intentionally has no login, and every client with network access can replace its note. Use synthetic data only.

1. Copy or clone this repository to Linux. If copying without `.git`, run `git init -b main`, `git add .`, `git commit -m "feat: add Kubernetes homelab"`. If Git already exists, ensure `main` contains all project files. Set a local Git identity if needed. Do not commit `.state`.
2. Run `bash scripts/install-node.sh`. This installs k3s `v1.34.11+k3s1`, including Traefik and local-path storage. The installer is downloaded to `.state` for inspection. Review it before executing if required by your environment. The kubeconfig grants cluster admin; keep mode 600.
3. Serve a read-only local Git remote (no GitHub required):

   ```bash
   mkdir -p .state/git
   git clone --bare . .state/git/repo.git
   # Run in a second terminal; restart this command after a node reboot.
   git daemon --reuseaddr --export-all --base-path="$PWD/.state/git" --listen=192.168.1.50 --port=9418 .state/git
   ```

   Replace `192.168.1.50` with the node's LAN IP. Restrict port 9418 to lab nodes/pod traffic with your firewall. Git daemon permits reads without authentication and has receive-pack disabled by default. All future demo changes go to this bare remote:

   ```bash
   git remote add lab "$PWD/.state/git/repo.git"
   git push lab main
   export REPO_URL=git://192.168.1.50/repo.git
   bash scripts/bootstrap.sh
   ```

4. Wait for deployment and certificate:

   ```bash
   kubectl -n notebook rollout status deployment/notebook --timeout=300s
   kubectl -n notebook wait certificate/notebook-tls --for=condition=Ready --timeout=180s
   ```

5. Add `192.168.1.50 notebook.lab.test` to the client's hosts file. Copy only `.state/ca/tls.crt` to the client. Verify its fingerprint against `openssl x509 -in .state/ca/tls.crt -noout -fingerprint -sha256` on the node. Never distribute `tls.key`.
6. Explicit trust works without modifying your OS: `curl --cacert ./tls.crt https://notebook.lab.test/`. On Ubuntu, copy the cert to `/usr/local/share/ca-certificates/homelab.crt` then run `sudo update-ca-certificates`. On Windows, use `certutil -user -addstore Root tls.crt` in the intended user's terminal. Firefox may require its own certificate import. Remove the root when retiring the lab (Windows: remove Homelab Root CA through Manage User Certificates; Ubuntu: delete that file then update certificates). Never use `curl -k` as evidence of trust.

Argo CD stays internal: `kubectl -n argocd port-forward svc/argocd-server 8081:443`, then open https://localhost:8081. Its UI uses its own self-signed certificate. Get the initial admin password with `kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d`; change it in the UI. Never save the password in evidence. The default Argo project is suitable only for this dedicated lab.

## Validation

`python -m unittest discover -s tests -v` tests the real HTTP app and persistence. `helm lint charts/notebook --strict` and `helm template notebook charts/notebook --namespace notebook > .state/rendered.yaml` check the chart. On Linux run `bash -n scripts/*.sh`; after bootstrap run `kubectl apply --dry-run=server -f .state/rendered.yaml` for API validation, followed by [the complete demo](docs/demo.md). Server dry-run requires cert-manager CRDs already installed.

See [decisions](docs/decisions.md), [restore](docs/restore.md) and [verification record](docs/verification.md). No CI service, paid infrastructure, remote Git hosting or automatic provisioning of a VM is required.
