---
permalink: /docs/adr/
---

# Method ADRs

These ADRs record the **controller method**, not a product architecture. Product ADRs (schema, tenancy, stack) stay in product repos.

| ADR | Title | Status |
| --- | --- | --- |
| [0001](0001-cos-worker-reviewer.md) | CoS, worker, and reviewer are separate roles | Accepted |
| [0002](0002-different-family-review.md) | Review is a different model family, posted as COMMENT | Accepted |
| [0003](0003-worktrees-and-parallel-tracks.md) | Worktrees isolate tracks; parallel only when files do not overlap | Accepted |
| [0004](0004-three-gate-classes.md) | Repository, staging, and production gates stay separate | Accepted |
| [0005](0005-goal-prompts.md) | Goal prompts are the standing instruction | Accepted |
| [0006](0006-meta-repo.md) | A meta-repo is a map, not a product | Accepted |
| [0007](0007-watchdog-heartbeat.md) | A 10-minute heartbeat watches running tracks | Accepted |
| [0008](0008-pre-dispatch-artifacts.md) | Pre-dispatch artifacts precede the goal prompt | Accepted |
| [0009](0009-stop-reasons-and-proposed-rule-changes.md) | Loops end in a stated stop reason; repeated failures become proposed rule changes | Proposed |

Status is accepted as of 2026-09-09, except ADR 0009, which is proposed (2026-12-10).
