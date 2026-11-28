# Security scanning

Every pull request and every push to `main` runs the **Security scan** workflow (`.github/workflows/security-scan.yml`). It is free: open-source CLIs, public advisory data, GitHub-hosted runners (free for public repositories), no token, no login, no paid GitHub security product.

## What it checks

| Check | Tool | Fails on |
| --- | --- | --- |
| Secrets in git history of the change (PR range, push range, or full history on the weekly run) | gitleaks 8.30.1 | any secret |
| Vulnerable dependencies in lockfiles | osv-scanner 2.7.1 | CVSS 7.0 or higher, or a `HIGH`/`CRITICAL` advisory |
| Vulnerable Python requirements | pip-audit 2.10.1 | any known vulnerability |
| Insecure code patterns | semgrep 1.187.0, `p/security-audit` | `ERROR` severity |
| Python code | bandit 1.9.4 | `HIGH` severity |

A last job, `security-scan result`, passes only when all five pass.

## How it stays safe

- Each scanner runs inside a throwaway `docker run --rm` container pinned by image digest. Only the checked-out workspace is mounted, read-only. The container has no keys, no secrets and no `GITHUB_TOKEN`, runs as a non-root user with all capabilities dropped, and is destroyed afterwards.
- Actions are pinned by full commit SHA. Tool binaries are verified against pinned SHA-256 values. Python tools install from hash-locked wheels only.
- Permissions are `contents: read`. There is no `pull_request_target`. Pull requests from forks are skipped.

## Reviewed exceptions

Exceptions live in the repository and go through review, with the reason written next to them: `.gitleaks.toml` and `.gitleaksignore` (gitleaks), `osv-scanner.toml` (osv-scanner), `.security/pip-audit-ignore.txt` (pip-audit), `.semgrepignore` and `.security/semgrep-ignore-rules.txt` (semgrep), `.security/bandit-baseline.json` (bandit). A real secret is never an exception: rotate it.

**A pull request cannot silence its own scan.** These files are read from the base branch (the pull request's base commit; for pushes, the previous tip; for manual and scheduled runs, the default branch), not from the change being scanned, and inline suppression comments (`gitleaks:allow`, `# nosemgrep`, `# nosec`) are ignored in CI. So an exception takes effect once it is merged, and a pull request that only adds an exception still shows red and needs a maintainer to merge it. Keep `.github/` under CODEOWNERS or branch protection, because a pull request can still edit the workflow file itself.

## Run gitleaks before you commit

Merge `.pre-commit-config.yaml` from this repository into yours, then `pre-commit install`. The hook is pinned to a commit SHA and reads `.gitleaks.toml`.
