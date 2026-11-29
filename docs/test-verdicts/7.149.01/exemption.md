---
item: 7.149.01
change: exemption all no-behaviour 924dd036e6f0
proposed_by: voc-lead-3h/features-step
reviewer: voc-eval/48
sha: b652ae2a1
tree: b81303db773c8601c13064d74ab173a47fe2d811
---

## Reasons

(The first review, voc-eval2/1 at d2d85fd36, below; then voc-eval/48's after-carry review.)

Agreed. The staged change touches no product root. Its code is the validate tooling's:
- `scripts/feature-gate-step.sh`, new: the features step's four parts, each run whatever the others return; the
  base taken locally as this tree's fork point; test overrides allowed only with the test switch and never in CI,
  and an override run exiting 3;
- `scripts/validate.sh`: the step now calls it, and its scheduling test list names the new test.

The rest is the CHANGELOG, docs/feature-tests/README.md, the versions and the stack baseline's version hashes. So no
product suite has anything to run.

I checked it myself in a scratch tree at d2d85fd36 holding the staged `feature-gate-step.sh`,
`feature-gate-step.test.mjs` and `validate.sh` (byte-equal with `cmp`). `node --test scripts/feature-gate-step.test.mjs`
was green: 12 tests, 12 pass. Each of five breaks turned named tests red:

- the stop-at-first-failure chain back (a `break` after a failed part): `a red check still runs the tests, ruff and
  pyright, and fails naming the check` and `each failed part is named, a passing one is not, and any one failed part
  fails the step`;
- the merge-base default dropped: `the real parts: the check strict against the fork point, …` and `a helper's tree
  whose base branch moved on compares against its fork point, not the tip`;
- `$base_ref` pasted into the check's command string: `with no base branch here the check falls back to the tip,
  says so, and is not strict`;
- an override run exiting 0: `a run with overridden parts names them and exits 3, never 0`;
- `! in_ci` dropped from `override_of`: `a stray override is ignored without the test switch, and in CI even with
  it`.

Restored byte for byte, the tests were green again (12 pass). The reason's count (twelve) and its description of
the tests match what I ran.

**After-carry review, voc-eval/48 at b652ae2a1 (tree b81303db, voc-lead's staged carry onto 7.149.00).** The staged
change against b652ae2a1 still touches no product root (nothing under voc-datalake/lambda, frontend/src or lib/stacks;
the stack baseline's version hashes only). `scripts/feature-gate-step.test.mjs` is byte-equal to e8aed92d9's;
`scripts/feature-gate-step.sh` differs from it in one comment line only (7.137.01 renumbered 7.149.01); `validate.sh`
calls the step and lists its test. In a scratch tree holding the three staged files, `node --test
scripts/feature-gate-step.test.mjs` was 12 pass; with the override run's `exit 3` made `exit 0`, "a run with
overridden parts names them and exits 3, never 0" went red (11 pass, 1 fail), and restored byte for byte, 12 pass
again. The exemption still describes the change accurately.
