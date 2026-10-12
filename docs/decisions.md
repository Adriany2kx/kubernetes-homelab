# Consequential decisions

## 001 — Single-node k3s with local-path storage

Accepted. One dedicated node, bundled Traefik and local-path volumes meet the restart recovery goal with little infrastructure. Recreate deployment strategy avoids concurrent writers during updates. A PVC survives pod replacement and node restart, but disk loss destroys it. Downtime is accepted; replication, distributed storage and high availability are outside scope. PVC pruning is disabled to protect it from automated Git deletion; deleting the namespace or PVC manually can still destroy data.

## 002 — Git is the delivery and rollback authority

Accepted. Argo CD renders the local Helm chart and reconciles main. Infrastructure controllers are bootstrapped in explicit dependency order; the sample app is managed by GitOps. A read-only LAN Git daemon avoids requiring remote hosting. Changes are pushed to a local bare repository; the daemon must be restarted after node restart. Git revert demonstrates rollback with auto-sync still enabled. A production deployment would need authenticated transport and a restricted Argo project.

## 003 — Local CA and portable backups

Accepted. An externally generated lab root is imported as a cert-manager CA issuer, with explicit client trust. It is reused after disk loss. The root private key remains in the lab, so this is suitable only for private synthetic-data exercises. Backups pause app writes and copy data, CA and committed Git history to off-node storage; restore rebuilds the cluster rather than coupling to internal datastore state. Manual restore and loss of changes after the backup are accepted. No backup is durable if kept only on the original disk.

## Official references checked 2026-10-12

- [k3s installation](https://docs.k3s.io/quick-start) and [versioned installation](https://docs.k3s.io/reference/env-variables)
- [k3s 1.34 release notes](https://docs.k3s.io/release-notes/v1.34.X): selected v1.34.11+k3s1, a fixed release rather than a moving channel; review supported versions before future reuse.
- [k3s networking](https://docs.k3s.io/networking/networking-services) and [local storage](https://docs.k3s.io/add-ons/storage)
- [cert-manager Helm installation](https://cert-manager.io/v1.20-docs/installation/helm/) and [CA issuer responsibilities](https://cert-manager.io/docs/configuration/ca/)
- [Argo releases](https://github.com/argoproj/argo-cd/releases), [Helm integration](https://argo-cd.readthedocs.io/en/stable/user-guide/helm/) and [auto-sync rollback restriction](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/)
- [k3s datastore backup](https://docs.k3s.io/datastore/backup-restore): internal datastore backups alone do not contain application volume data. This project uses reconstruction instead.
