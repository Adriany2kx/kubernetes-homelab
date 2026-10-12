# Personal homelab roadmap

The current foundation is implemented; live deployment and recovery verification are still pending. Items below are plans, not installed services. Add one useful capability at a time, retaining the existing chart and runbook conventions.

| Stage | Planned work | Done when |
| --- | --- | --- |
| 1. Prove the foundation | Run the existing deployment, update, Git revert, restart and disk-loss exercises on a dedicated Linux node. Record hardware, versions, downtime and restore time. | All acceptance criteria in docs/demo.md have dated evidence; off-node backup is restored successfully. |
| 2. Make operations repeatable | Start the local Git daemon through a managed service; schedule off-node backups with failure reporting and retention. Document upgrades and CA renewal. | Reboot restores reconciliation without a manual daemon command; a scheduled backup and its restore pass; failed backups are visible. |
| 3. Add visibility | Choose a small metrics and logging setup after measuring node capacity. Track disk space, app health, certificate expiry and backup age. | A deliberately stopped app or failed backup produces a useful alert; resource overhead is recorded. |
| 4. Add personal services | Select the first service based on an actual need, such as a dashboard, bookmarks or a private knowledge base. Add a dedicated chart, storage definition and recovery instructions. | The service has a working update/revert exercise, access control where needed, and a tested backup/restore. |
| 5. Improve private access and secrets | Choose private remote access, authenticated GitOps repository access and a secrets workflow before using real personal data. Restrict Argo permissions. | Secrets are absent from Git history; access is limited to intended users; credentials can be rotated and recovered. |
| 6. Reassess hardware and storage | Measure CPU, memory, disk and recovery requirements before adding nodes or changing storage. Record any consequential tradeoff in an ADR. | A concrete capacity or recovery requirement justifies the change and the revised failure scenarios pass. |

## Working rules

- Keep the repository private. Private hosting still does not make secrets safe to commit.
- Store runtime files under ignored `.state/`; keep off-node backups outside the original node disk.
- Use synthetic data until access controls and recovery have been verified.
- New services must include deployment instructions, resource requests, persistent-data handling where needed, and meaningful validation.
- Preserve the glossary in CONTEXT.md. Service interruption remains acceptable; multiple nodes alone do not establish high availability.
- Keep environment addresses and secrets out of shared examples. Use a narrowly scoped read-only credential if Argo later reads the private GitHub remote directly.

No new service, monitoring stack or additional hardware is selected or provisioned by this roadmap.
