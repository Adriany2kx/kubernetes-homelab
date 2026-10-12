#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
: "${REPO_URL:?Set REPO_URL to the read-only git daemon URL}"
for tool in kubectl helm openssl; do command -v "$tool" >/dev/null; done
umask 077
mkdir -p .state/ca
helm upgrade --install cert-manager oci://quay.io/jetstack/charts/cert-manager --version v1.20.4 --namespace cert-manager --create-namespace --set crds.enabled=true --wait --timeout 5m
if [[ ! -f .state/ca/tls.key && ! -f .state/ca/tls.crt ]]; then
  openssl req -x509 -newkey rsa:3072 -nodes -days 3650 -subj '/CN=Homelab Root CA' -addext 'basicConstraints=critical,CA:TRUE' -addext 'keyUsage=critical,keyCertSign,cRLSign' -keyout .state/ca/tls.key -out .state/ca/tls.crt
fi
openssl x509 -in .state/ca/tls.crt -noout -checkend 86400
kubectl -n cert-manager create secret tls lab-ca --key=.state/ca/tls.key --cert=.state/ca/tls.crt --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f platform/issuer.yaml
kubectl wait clusterissuer/lab-ca --for=condition=Ready --timeout=120s
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -n argocd --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.4.8/manifests/install.yaml
kubectl -n argocd rollout status deployment/argocd-repo-server --timeout=300s
kubectl -n argocd rollout status deployment/argocd-server --timeout=300s
kubectl -n argocd rollout status statefulset/argocd-application-controller --timeout=300s
# Render only the repo URL; no credentials belong in this manifest.
python3 - "$REPO_URL" <<'PY' | kubectl apply -f -
import json, pathlib, sys
print(pathlib.Path("platform/application.yaml").read_text().replace("REPO_URL", json.dumps(sys.argv[1])))
PY
