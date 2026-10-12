# Manual disk-loss recovery

This restores portable application data into a newly provisioned cluster. It does not restore the old Kubernetes database or PV identity. Use a new dedicated node with the same LAN address (only after the old node is offline), or update hosts and REPO_URL. Requires the archive, its checksum and the same prerequisites as README.

1. Verify `sha256sum -c homelab-TIMESTAMP.tar.sha256` from the directory holding the archive. Inspect `tar -tf homelab-TIMESTAMP.tar`. Archives contain the CA private key: keep them access restricted, encrypted by your backup storage, and never commit them.
2. In an empty recovery workspace extract the **trusted archive you created**: `tar -xf /path/homelab-TIMESTAMP.tar`. Clone its bundle: `git clone -b main .state/backup/repository.bundle restored`. Copy the recovered `.state` into `restored/.state`, then `cd restored`. The bundle must contain main; the recorded revision is in `.state/backup/revision.txt`. Check it against `git rev-parse HEAD` and investigate mismatches before proceeding. The repository backup captures committed changes only.
3. Follow README node installation, bare repository creation and git daemon setup. The recovered `.state/ca` causes bootstrap to reuse the CA. Export REPO_URL and run bootstrap. Wait for notebook rollout so the new PVC is provisioned.
4. Pause reconciliation and writes:

   ```bash
   kubectl -n argocd patch application notebook --type=merge -p '{"spec":{"syncPolicy":{"automated":null}}}'
   kubectl -n notebook scale deployment notebook --replicas=0
   kubectl -n notebook wait --for=delete pod -l app=notebook --timeout=120s
   pv=$(kubectl -n notebook get pvc notebook-data -o jsonpath='{.spec.volumeName}')
   path=$(kubectl get pv "$pv" -o jsonpath='{.spec.hostPath.path}')
   printf '%s\n' "$path"
   ```

5. Confirm the path is the **new notebook PV** under `/var/lib/rancher/k3s/storage/`. Restore into that path only; do not use an old PV path:

   ```bash
   [[ "$path" == /var/lib/rancher/k3s/storage/* ]] || exit 1
   sudo tar -C "$path" -xf .state/backup/data.tar
   sudo chown -R 1000:1000 "$path"
   kubectl -n notebook scale deployment notebook --replicas=1
   kubectl -n argocd patch application notebook --type=merge -p '{"spec":{"syncPolicy":{"automated":{"prune":true,"selfHeal":true}}}}'
   kubectl -n notebook rollout status deployment/notebook --timeout=180s
   ```

6. Check HTTPS using the original client root cert, compare the note with the backup point and record Argo Synced/Healthy, Certificate Ready and the CA fingerprint. If interrupted after pausing reconciliation, run the two resume commands in step 5. Keep the archive until restore has passed.

Recovery point is the most recent successful backup; restore time is measured manually. CA expiry/revocation and rotation are operator responsibilities. A missing or compromised CA requires generating a replacement and explicitly updating client trust; do not silently substitute a new root.
