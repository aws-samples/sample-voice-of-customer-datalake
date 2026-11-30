---
item: 7.185.00
change: exemption all no-behaviour 4cf4549f46fa
proposed_by: voc-mp-b/author
reviewer: voc-eval/92
sha: 7cc46c459
tree: 4cc0667cb996a99b66167f1e19640e3538663a55
---

## Reasons

Agreed. The commit (ee983dd3f) touches no product root: nothing under voc-datalake/lambda, frontend/src or lib/stacks;
the e2e folder's README only, the versions and the stack baseline's version hashes. Its code is the validate tooling's:
- `scripts/mock-e2e.sh`, new: it starts the dev mock and Vite on OS-chosen 127.0.0.1 ports, runs the mock e2e suite,
  and stops only what it started;
- `scripts/validate.sh`: the opt-in `e2e` lane and `e2e-mock` group (taken only when named, or by `--failed` after
  such a run), and its scheduling step now lists `scripts/mock-e2e.test.mjs`.

So no product suite has anything to run, and the registry's runners cannot register a `node --test` spec.

I checked it myself in a scratch tree holding the commit's `scripts/`. `node --test scripts/mock-e2e.test.mjs` was
green: 13 tests, 13 pass. Each of five breaks turned named specs red at their own assertions:
- the stop no longer signals a server's process group (only its own pid): "stops a server's children too, and the
  servers on a TERM mid-run";
- validate.sh's opt-in no longer exempts `--failed` (the `FAILED_ONLY` condition dropped): "is rerun by --failed after
  a red run, never passed as skipped";
- the opt-in taken out (an unnamed run keeps the step): "is opt-in: a run that does not name it leaves it out…" and
  "is left out by --failed after a red default run, which never took it";
- the script always exits 0: "exits with Playwright's code…", "is rerun by --failed after a red run…" and "says how
  to install a missing Playwright browser";
- the missing-browser hint dropped: "says how to install a missing Playwright browser".

Restored byte for byte, the file was 13 pass again, and no process of those runs was left behind. I did not try a
break that signals every process on the machine (the "stops only what it started" spec's claim): it would stop other
sessions' work. The exemption's reason describes the change accurately.

**After-carry review, voc-eval/92 at 7cc46c459 (tree 4cc0667c, voc-lead's carry of 7.167.00 as 7.185.00).** The staged
change against 7cc46c459 still touches no product root: scripts/mock-e2e.sh, its test and validate.sh's opt-in step,
the CHANGELOG, the versions and the baseline's hashes (validate.sh's scheduling line keeps both test files, the merge's
one conflict). In a scratch tree holding the staged scripts/, `node --test scripts/mock-e2e.test.mjs` was 13 pass; the
stop without the process group and the opt-in taken out were red again (1 and 2 specs), and restored byte for byte, 13
pass. The exemption, unchanged (4cf4549f46fa), still describes the change.
