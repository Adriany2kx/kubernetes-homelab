# Verification record — 2026-10-12

Executed on the Windows development workstation:

- Four Python unittest cases passed against the real localhost HTTP server: note write/read and disk contents, invalid input preserving data, health/unknown routes, and storage errors. Tests required approved execution outside the sandbox because localhost connections were blocked.
- Helm 3.19.0 `lint --strict`: one chart passed; optional icon recommendation only.
- `helm template`: five resources rendered. Standard-library assertions checked resource count, expected kinds, release value, security context and PVC protection. Rendered code compiled as Python.
- Git Bash `bash -n` passed for install-node, bootstrap and backup scripts using approved execution outside the sandbox.
- Git whitespace check passed.

Not executed: Linux installation, Kubernetes API server dry-run, image pull, Argo reconciliation, ingress/CA issuance and client trust, actual reboot, off-node backup and disk-loss restore. No kubectl context is configured; Docker/WSL runtime access was unavailable during environment inventory. Run docs/demo.md on a dedicated Linux node to collect those results. These are pending demonstrations, not passing claims.

Versions are fixed for repeatability, not an assertion that they remain the newest or suitable indefinitely. Review supported releases before future reuse. No global dependency installation, remote repository or paid resource was created.
