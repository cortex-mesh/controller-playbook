# ADR 0009: Loops end in a stated stop reason; repeated failures become proposed rule changes

- Status: Proposed
- Date: 2026-12-10
- Amends: [ADR 0007](0007-watchdog-heartbeat.md) (escalation and watchdog)
- Related: [ADR 0002](0002-different-family-review.md), [ADR 0004](0004-three-gate-classes.md), cortex ADR-146 (bounded retries and a task resume record; private repo, `docs/adr/ADR-146-bounded-retries-terminal-states-and-task-resume-record.md`), cortex ADR-108 (self-improving skills and prompt evolution; private repo, stub)

## Context

ADR 0007 caps escalation: capture evidence, one REVISE, stop the track and escalate, with no attempt 4. The cap says when to stop but not how a stop is described, so a log row can read "stopped" whether the track needs a human, hit a wall, or simply finished. The next attempt after a REVISE is also told "fix the review" without a rule that it gets the exact failing checks and findings.

Separately, the method has no rule for how repeated failures are noticed or who approves the resulting change. Left informal, the options are that nothing changes, or that someone adds an unsupervised self-editing loop that rewrites skills overnight. The second is the failure to avoid: a loop that measures its own prompts can drift toward its proxy metric, and skills are instructions the owner has to be able to read and trust.

## Decision

### 1. Every REVISE or escalation loop ends with a stated stop reason

A loop is a REVISE sequence, a CI-fix or review-fix cycle, or a watchdog escalation. A loop that needs a human ends in exactly one of three stop reasons. A loop the CoS can unblock itself (for example a logged-out host) has not stopped; it stays `BLOCKED` per ADR 0007 and keeps going.

- **accepted**: the gate evidence exists on the current head (this-SHA CI green, COMMENT review clean on this head).
- **blocked**: the next useful step needs access, information or a decision that only a human can give.
- **exhausted**: any applicable retry limit is reached: ADR 0007's same-blocker rule (evidence, one REVISE, then stop), the REVISE cap of 3 as an absolute ceiling, the same finding returning with no new diff or evidence, or a time or cost limit.

Exhausted never counts as accepted, and is never `AWAITING GATE`. The producer does not declare itself accepted; the CoS derives it from CI and the review on the current head.

**How each reason is recorded and shown, using the existing contracts (no new event, state or column):**

| Stop reason | GATE log row (`note` starts with the reason) | Status file | Human-visible line |
| --- | --- | --- | --- |
| accepted | `GATE`, `stop=accepted` | `state: AWAITING GATE`, `next_action: GATE` | `WAITING ON YOU: merge PR #N` |
| blocked | `HUMAN`, `stop=blocked: <what is missing>` | state unchanged, `next_action: HUMAN` | `WAITING ON YOU: <the access or decision needed>` |
| exhausted | `HUMAN`, `stop=exhausted: <which limit>` | `state: REVISE`, `review_round` as reached, `next_action: HUMAN` | `WAITING ON YOU: accept residual, unlock REVISE, split, or drop` |

`HUMAN` is already the human-stop row in `gate-log/v1`, and "accept residual / unlock REVISE" is already the human action in ADR 0007, so the `gate-log/v1` columns, events and the status and graph schemas are unchanged. The `note` carries no names, IPs or hosts.

### 2. The next attempt is handed the exact failures

A REVISE brief contains, not summarises:

- the failing checks: command, head SHA, and the failing excerpt (trimmed to the failing step, with a pointer to the full output);
- the review findings, verbatim, with severity and location;
- the findings still open from the previous round, each marked as new or recurring.

A recurring finding with no new evidence is a reason to stop as `exhausted`, not to repeat the same REVISE.

### 3. Repeated failures become proposed rule changes, never applied unsupervised

- **Candidate ledger.** Whenever a REVISE or stop happens, the CoS appends one row per finding or failing check to a local append-only candidate ledger kept next to the GATE log: date, a **recurrence key** (the check name or review-finding class plus a normalised failure signature), and a link to the review or CI run. The link is required, so each occurrence can be checked.
- **Candidate.** A recurrence key with **2 or more** ledger rows (across tracks or PRs, with no week boundary) that has not been proposed or declined in the last 8 weeks.
- **Weekly proposals.** Once a week the CoS reads the whole ledger, not only that week's rows, and drafts one proposal per candidate: one proposed change to a skill, test, hook or rule, with the linked occurrences, the exact change, and how it would be checked. A week with no candidates produces no message.
- **Nothing applies without the product owner's explicit yes** to that specific proposal, in their own words. A proposal is not applied by an agent's say-so, by a timer, or by silence. A declined proposal is logged so it is not re-proposed within the window.
- An approved proposal ships as an ordinary PR through the existing gates in [ADR 0004](0004-three-gate-classes.md) and the review rule in [ADR 0002](0002-different-family-review.md).
- There is no unsupervised "dreaming": no job rewrites skills, prompts or hooks from logs on its own.

## Alternatives considered

1. **Leave ADR 0007 as is.** Rejected: the stop is unlabelled and the retry brief is unspecified.
2. **Add a new GATE log event, column or status state for stop reasons.** Rejected for now: it would change `gate-log/v1`, the status and graph schemas, and the tools that read them. The existing `GATE` and `HUMAN` rows plus a `note` prefix carry the same fact.
3. **Auto-apply proposed skill changes after a clean eval.** Rejected: evals do not exist for most skills, and the owner must be able to read what changes.
4. **Threshold of 1 or 3.** One is noise; three is slow and misses fast-recurring failures. Two matches "seen again". The CORTEX-side ADR-108 sketch mentions three; this ADR uses two for proposals, which need approval anyway, so a false positive costs a glance.
5. **Edit ADR 0007 in place.** Rejected: 0007 is accepted and this changes behaviour, so it gets its own proposed ADR with a short pointer in 0007.

## Consequences

- A stop is described the same way in the GATE log, the status line and the PR.
- REVISE rounds converge faster because they start from the exact failure.
- The product owner sees a short weekly list of proposed method changes instead of silent drift or silent nothing.
- The CoS carries a weekly routine and a small amount of log reading. Weeks with nothing to propose stay silent.
- Proposals can be wrong. The yes gate and the ordinary PR gates are the control.
- The CoS keeps one more local file, the candidate ledger. Accepting this ADR does not by itself change tools: `scripts/graph-lint` and `scripts/track-status` are unchanged.
