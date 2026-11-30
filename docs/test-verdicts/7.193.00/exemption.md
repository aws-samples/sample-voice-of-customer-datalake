---
item: 7.193.00
change: exemption all no-behaviour 7f32b5eb032d
proposed_by: voc-mp-e/author
reviewer: voc-eval/99
sha: 53b496ea7
tree: 5fa9bcb7ac01ce2fdf13f83dc6d79c00b9e99bf4
---

## Reasons

Agreed. The staged change touches no product root: nothing under voc-datalake/lambda, frontend/src or lib/stacks; the
stack baseline's version hashes only. Its code is the validate tooling's:
- `scripts/validate-sampler.mjs`, new: the opt-in, read-only sampler;
- `scripts/validate.sh`: it starts the sampler only with VALIDATE_SAMPLE=1, stops it before the report, and its
  scheduling step lists the new test file.

The rest is the CHANGELOG, the versions and the baseline's hashes. So no product suite has anything to run, and the
gate's runners cannot register a `node --test` spec.

On the carry onto 7.192.00 the sampler, its tests and validate.sh's start and stop blocks are the first commit's line
for line. The scheduling line now lists all three test files (feature-gate-step, mock-e2e and validate-sampler).

I checked it again in a scratch tree holding the staged `scripts/` (byte-equal to the staged tree above). `node --test
scripts/validate-sampler.test.mjs` was green: 9 tests, 9 pass. Each of the first review's five breaks turned its named
spec red at its own assertion again (8 pass and 1 fail, or 6 and 3 for the swap):
- validate.sh's start block forced off (`if false; then`): "is started by validate.sh only when VALIDATE_SAMPLE=1,
  and none of its samplers outlives the run";
- `alive()`'s zombie test made `return stat !== null;`: "counts an exited --parent that nobody has reaped yet (a
  zombie, which a signal 0 still reaches) as gone";
- the reparent check (`process.ppid !== startedBy`) forced false: "stops by itself when the shell that started it
  exits (it is handed to another parent)", red within its bound, not a hang;
- the swap read as SwapTotal alone: the meminfo, row, and header-and-rows specs;
- the node-binary check dropped from `countVitestWorkers`: "counts only vitest's forked workers …, not the main
  vitest or a shell naming it".

After each break, restored byte for byte, the file was 9 pass again. The reason's count (nine) and its description of
the specs still match what I ran.

(The first review of this exemption, at 69e565ac0 as voc-eval/56, is the one this record replaces for the carry.)
