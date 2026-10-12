# Portfolio demonstration runbook

Run from the Linux checkout after README setup. Save dated terminal output and screenshots in an evidence directory **outside Git**, omitting secrets. Record node IP, `git rev-parse HEAD`, `kubectl version`, `helm version` and start/end timestamps. Expected results below are acceptance criteria, not claimed outcomes.

## Deploy and trust

```bash
kubectl -n argocd get application notebook
kubectl -n notebook get pods,pvc,ingress,certificate
curl --cacert .state/ca/tls.crt --resolve notebook.lab.test:443:192.168.1.50 https://notebook.lab.test/
curl --cacert .state/ca/tls.crt --resolve notebook.lab.test:443:192.168.1.50 -X POST --data-binary 'survives recovery' https://notebook.lab.test/note
```

Replace the IP in every command. Expect Argo Synced/Healthy, certificate Ready, Bound PVC, release v1 and saved true. A GET must return the saved note. An untrusted client without the CA should fail certificate validation.

## Update and rollback

Change `release: "v1"` to `release: "v2"` in `charts/notebook/values.yaml`.

```bash
git add charts/notebook/values.yaml
git commit -m "feat: demonstrate notebook v2"
git push lab main
kubectl -n argocd annotate application notebook argocd.argoproj.io/refresh=hard --overwrite
```

Wait until `kubectl -n argocd get application notebook -o yaml` shows Synced/Healthy and `status.sync.revision` matches the commit. GET must show v2 and the same note. Record both. Then:

```bash
git revert --no-edit HEAD
git push lab main
kubectl -n argocd annotate application notebook argocd.argoproj.io/refresh=hard --overwrite
```

Wait for the revert revision and verify v1 plus the unchanged note. Argo auto-sync makes `argocd app rollback` unsuitable here; Git revert is the rollback mechanism. No data schema migration is involved.

## Restart recovery

Record the note and PVC/PV names. Run `sudo reboot`; service interruption is expected. Reconnect, restart the read-only Git daemon from README, and wait for the node and deployment to become Ready. Repeat the trusted GET: expect the same note. Record downtime and application health. This demonstrates restart recovery, not high availability.

## Disk-loss recovery

Mount separate off-node storage at a directory you choose; verify with `findmnt -T /mnt/lab-backup` that it is genuinely separate from the node disk. Run:

```bash
BACKUP_DIR=/mnt/lab-backup bash scripts/backup.sh
```

Check the archive SHA-256 and copy it somewhere that survives loss of the node. Follow [restore.md](restore.md) on a **new disposable node**, leaving the original intact for comparison. Expect the note at the backup point and the original CA fingerprint. Record elapsed restore time and any lost updates since the backup. Do not claim success until the HTTPS response has been checked.

## Troubleshooting

- Pending PVC: inspect `kubectl -n notebook describe pod -l app=notebook` and PVC events; local-path binds when a consumer is scheduled.
- Argo comparison errors: confirm git daemon is running and reachable from pods, branch main exists and the bare remote contains the commit.
- TLS failure: check client hosts/IP, CA fingerprint, Certificate events and `kubectl describe clusterissuer lab-ca`.
- Container failure: `kubectl -n notebook logs deploy/notebook`; inspect events for image pulls or volume permissions.
- Restart failure: `sudo journalctl -u k3s -b`; check free disk and service state.
