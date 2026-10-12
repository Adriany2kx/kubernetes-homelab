#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .state
curl -fLsS https://get.k3s.io -o .state/install-k3s.sh
sudo env INSTALL_K3S_VERSION=v1.34.11+k3s1 sh .state/install-k3s.sh
mkdir -p "$HOME/.kube"
sudo cat /etc/rancher/k3s/k3s.yaml > "$HOME/.kube/config"
chmod 600 "$HOME/.kube/config"
kubectl wait node --all --for=condition=Ready --timeout=180s
