# ADR 0009: Loops end in a stated stop reason; repeated failures become proposed rule changes

- Status: Proposed
- Date: 2026-12-10
- Amends: [ADR 0007](0007-watchdog-heartbeat.md) (escalation and watchdog)
- Related: [ADR 0002](0002-different-family-review.md), [ADR 0004](0004-three-gate-classes.md), cortex ADR-146 (bounded retries and a task resume record; private repo, no public link), cortex ADR-108 (self-improving skills and prompt evolution; private repo, stub)

## Context

ADR 0007 caps escalation: capture evidence, one REVISE, stop the track and escalate, with no attempt 4. The cap says when to stop but not how a stop is described, so a log row can read "stopped" whether the track needs a human, hit a wall, or simply finished. The next attempt after a REVISE is also told "fix the review" without a rule that it gets the exact failing checks and findings.

Separately, the method has no rule for how repeated failures are noticed or who approves the resulting change. Left informal, the options are that nothing changes, or that someone adds an unsupervised self-editing loop that rewrites skills overnight. The second is the failure to avoid: a loop that measures its own prompts can drift toward its proxy metric, and skills are instructions the owner has to be able to read and trust.

## Decision

### 1. Every REVISE or escalation loop ends with a stated stop reason

A loop is a REVISE sequence, a CI-fix or review-fix cycle, or a watchdog escalation. A loop that needs a human ends in exactly one of three stop reasons. A loop the CoS can unblock itself (for example a logged-out host) has not stopped; it stays `BLOCKED` per ADR 0007 and keeps going.

- **accepted**: the complete repository gate of [ADR 0004](0004-three-gate-classes.md) is satisfied on the current head: current-head CI green **or verified no-CI**, the different-family COMMENT review clean on this head, the product check, the mutation proof where ADR 0004 requires one, and the size cap.
- **blocked**: the next useful step needs access, information or a decision that only a human can give.
- **exhausted**: any applicable retry limit is reached (a limit is never raised by this ADR): ADR 0007's same-blocker rule (evidence, one REVISE, then stop), the REVISE cap of 3 as an absolute ceiling, the same finding returning with no new diff or evidence, or a time or cost limit.

Exhausted never counts as accepted, and is never `AWAITING GATE`. The producer does not declare itself accepted; the CoS derives it from CI and the review on the current head.

**How each reason is recorded and shown, using the existing contracts (no new event, state or column):**

| Stop reason | GATE log row (`note` starts with the reason) | Status file | Human-visible line |
| --- | --- | --- | --- |
| accepted | `GATE`, `stop=accepted` | `state: AWAITING GATE`, `next_action: GATE` | `WAITING ON YOU: merge PR #N` |
| blocked | `HUMAN`, `stop=blocked: <what is missing>` | state unchanged, `next_action: HUMAN` | `WAITING ON YOU: <the access or decision needed>` |
| exhausted | `HUMAN`, `stop=exhausted: <which limit>` | `state: REVISE`, `review_round` as reached, `next_action: HUMAN` | `WAITING ON YOU:` accept residual, split, or drop; plus **unlock REVISE only below the cap** (see below). For `blocked`, the owner's `decision=resume` is the release |

`HUMAN` is already the human-stop row in `gate-log/v1`, and "accept residual / unlock REVISE" is already a human action in ADR 0007, so the `gate-log/v1` columns and events and the status and graph schemas are unchanged. The `note` carries no names, IPs or hosts. Two precise rules make the row usable by a resumed CoS:

- **Per-track scope.** A `blocked` or `exhausted` `HUMAN` row (its note begins `stop=`) **names the affected node** and, when known, the PR and head SHA (a bare `~` node means the whole goal, as in the sample's production row). The latest `stop=` row for a node **pauses that node**. A `HUMAN` row whose note begins `decision=` is a human decision, never a pause. A pause ends only with a later event for the same node: `REVISE n` (below the cap), `SPLIT`, `GATE`, or a human decision row naming the node, PR and head:
  - `decision=resume: <what was provided>`: the owner supplied the missing access, information or decision for a `blocked` stop; the CoS continues the node and the status file leaves `next_action: HUMAN`.
  - `decision=accept-residual: <what was accepted>`: a release (see below).
  - `decision=drop`: **terminal**; the node is closed, is never re-dispatched, and no further rows are appended for it except a `SPLIT` that replaces it.
  
  These log rows override a stale worker status file or tool inference: the CoS reads the log, not the worker, for whether a node is paused. While paused the node's status file has `next_action: HUMAN`, which **suppresses the 10-minute WORKING heartbeat** for that node (ADR 0007 already replaces the drip with a one-shot reminder at a human stop). Other nodes continue.
- **Unlock is limit-specific.** "Unlock REVISE" appends the next numbered `REVISE` row, so it is offered only when the loop stopped **below** the REVISE cap (for example the repeated-defect or one-REVISE same-blocker rule at round 1 or 2). If the stop was at round 3 there is no REVISE 4: the human actions are accept residual, split, or drop.
- **Accept residual is a human override, not a gate pass.** The owner accepting unresolved findings is recorded as the `HUMAN` decision row above and releases the PR to the owner's own merge. It does not satisfy `accepted`, so the loop's stop reason stays `exhausted` and the CoS writes no `GATE` `stop=accepted` row for it. The PR is described as merged with accepted residual, naming the findings.

Illustration only (not a fixture; `examples/sample-gate-log.tsv` is unchanged and its existing rows are never rewritten, since the log is append-only; new `GATE` rows start their note with `stop=accepted` once this ADR is accepted). A node that exhausts its REVISE cap:

```
2026-09-02T10:00:00Z	DISPATCH	example-node	~	~	phase 1
2026-09-02T11:00:00Z	REVISE 1	example-node	example-app#7	1111111	recurring: <finding class>
2026-09-02T12:00:00Z	REVISE 2	example-node	example-app#7	2222222	recurring: <finding class>
2026-09-02T13:00:00Z	REVISE 3	example-node	example-app#7	3333333	recurring: <finding class>
2026-09-02T14:00:00Z	HUMAN	example-node	example-app#7	4444444	stop=exhausted: REVISE cap 3 reached
```

### 2. The next attempt is handed the exact failures

A REVISE brief contains, not summarises:

- the failing checks: command, head SHA, and the failing excerpt (trimmed to the failing step, with a pointer to the full output);
- the review findings, verbatim, with severity and location;
- the findings still open from the previous round, each marked as new or recurring.

A recurring finding with no new evidence is a reason to stop as `exhausted`, not to repeat the same REVISE.

### 3. Repeated failures become proposed rule changes, never applied unsupervised

- **Candidate ledger.** Whenever a review finding or a CI failure is **first observed**, whether or not it later causes a REVISE or a stop (so a failure that is fixed and passes on the next push still counts), the CoS appends one row to a local append-only candidate ledger kept next to the GATE log: an ISO-8601 UTC timestamp (used for every trailing-window and after-disposition comparison, so same-day rows order deterministically), a **recurrence key** (built as below), the raw signature kept in a separate column, and a link to the review or CI run, which also serves as the occurrence id (a second row with the same link and key is dropped as a duplicate). The link is required, so each occurrence can be checked.
  - **Recurrence key construction.** `<kind>:<name>:<sig>` where `kind` is `ci` or `review`; `name` is the failing check or step name, or for a review the finding's class label (a short lowercase slug from the reviewer's own wording such as `race-condition` or `missing-test`) plus the repo-relative file path; `sig` is the first 12 hex characters of the SHA-256 (UTF-8) of the **signature line** after the normalisation below. The signature line is, for a CI failure, the first line of the failing step's output that contains `error`, `fail`, `assert` or `exception` (case-insensitive), or the first non-empty line if none does; for a review finding, its title. **Normalisation, in this order:** (1) Unicode NFKC; (2) lowercase; (3) replace each ISO-8601 timestamp with `<ts>`; (4) replace each run of 7 or more hex digits `[0-9a-f]{7,}` with `<hex>`; (5) replace each absolute path prefix, the regex `(/[^\s/:'"]+)+/`, with `<path>/`; (6) replace each remaining digit run of 4 or more with `<n>`; (7) collapse every whitespace run to one space and trim. A later CoS **reuses the first-assigned key** for a failure it judges the same by those fields, and **the first-assigned key stays authoritative** where a semantic match is documented in the ledger row even if a recomputed `sig` differs; when it is unsure it records a new key and a note rather than merging, so a missed match costs one occurrence, never a false proposal.
- **Candidate.** A recurrence key with **2 or more distinct occurrence ids** (each a different review or CI run, not two rows for the same run) inside the trailing **8 weeks**, counted only **after that key's last `approved` or `declined` disposition**, across tracks or PRs, with no week boundary, and with **no proposal currently open** for the key. An old pair that was already approved or declined does not re-qualify; only new occurrences after the disposition count.
- **Weekly proposals.** Once a week the CoS reads the whole ledger, not only that week's rows, and drafts one proposal per candidate: one proposed change to a skill, test, hook or rule, with the linked occurrences, the exact change, and how it would be checked. A week with no candidates produces no message.
- **Nothing applies without the product owner's explicit yes** to that specific proposal, in their own words. A proposal is not applied by an agent's say-so, by a timer, or by silence. Every proposal gets a stable **proposal id** (a short hash of the recurrence key plus the exact proposed change text). Each disposition row (`proposed`, `approved`, `declined`) carries the proposal id, the recurrence key and a UTC timestamp. The `proposed` row also retains the **exact proposal text** or an immutable permalink to it, so a later yes can be matched to what was approved. The `approved` and `declined` rows carry the **evidence of the owner's specific yes or no**: a permalink to their reply, or their reply quoted verbatim. `proposed` does not reset the window. While a proposal is open (proposed, not yet approved or declined), new occurrences **attach to that proposal** and never create a second one for the same key. This makes the weekly pass deterministic and auditable.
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
