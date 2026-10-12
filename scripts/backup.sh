#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${BACKUP_DIR:?Set an existing off-node mounted directory}"
[[ -d "$BACKUP_DIR" ]]
[[ -z "$(git status --porcelain --untracked-files=normal)" ]]
[[ "$(kubectl -n argocd get application notebook -o jsonpath='{.status.sync.status}')" == Synced ]]
[[ "$(kubectl -n argocd get application notebook -o jsonpath='{.status.sync.revision}')" == "$(git rev-parse HEAD)" ]]
umask 077
backup="$BACKUP_DIR/homelab-$(date -u +%Y%m%dT%H%M%SZ).tar"
[[ ! -e "$backup" ]]
# Recreate the cluster from Git; back up portable application data and CA only.
kubectl -n argocd patch application notebook --type=merge -p '{"spec":{"syncPolicy":{"automated":null}}}'
resume() {
  kubectl -n notebook scale deployment notebook --replicas=1
  kubectl -n argocd patch application notebook --type=merge -p '{"spec":{"syncPolicy":{"automated":{"prune":true,"selfHeal":true}}}}'
}
trap resume EXIT
kubectl -n notebook scale deployment notebook --replicas=0
kubectl -n notebook wait --for=delete pod -l app=notebook --timeout=120s
pv=$(kubectl -n notebook get pvc notebook-data -o jsonpath='{.spec.volumeName}')
path=$(kubectl get pv "$pv" -o jsonpath='{.spec.hostPath.path}')
[[ "$path" == /var/lib/rancher/k3s/storage/* ]]
mkdir -p .state/backup
sudo tar -C "$path" -cf .state/backup/data.tar .
sudo chown "$(id -u):$(id -g)" .state/backup/data.tar
git bundle create .state/backup/repository.bundle --all
git rev-parse HEAD > .state/backup/revision.txt
tar -cf "$backup" .state/backup/data.tar .state/backup/repository.bundle .state/backup/revision.txt .state/ca
sha256sum "$backup" > "$backup.sha256"
printf 'Backup: %s\n' "$backup"
