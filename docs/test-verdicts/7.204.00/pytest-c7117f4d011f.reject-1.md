---
item: 7.204.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_apply_needs_an_operator_and_the_owners_confirmation
digest: 2150ef3b1af5e2a7ca6217fb4d647f66e3c0e4dbb7a4d1181892d4c25f7d689c
verdict: REJECT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 04458a09a
tree: f7e6d7db8f5b5915c9157f4a60fd5aca9e1107e3
checks:
  tests_item: false
  real_path: true
  fails_on_break: false
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

`--apply` of the redrive is the owner's to run: it needs `--operator`, the operator's named `--profile` and a typed
`redrive` confirmation, and without that confirmation nothing is done ("not confirmed: nothing done", exit 1).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_apply_needs_an_operator_and_the_owners_confirmation
```

Run from the root of a scratch tree checked out at 04458a09a (the author's committed tree), with `-c`, `--rootdir` and
the node id pointing into it (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The owner's answer is ignored: `main` asks, then goes on whatever was typed. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -417,1 +417,1 @@
-    if args.apply and ask(f'Type {CONFIRM!r} to redrive and delete the batches (the owner\'s decision): ').strip() != CONFIRM:
+    if args.apply and ask(f'Type {CONFIRM!r} to redrive and delete the batches (the owner\'s decision): ').strip() is None:
```

## Red

Not red: the test passes with the confirmation ignored.

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_apply_needs_an_operator_and_the_owners_confirmation
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **tests_item / fails_on_break (false).** The confirmation case answers `no` and asserts exit 1 and that a prompt
  was asked. With the answer ignored, `main` goes on to `_aws_clients` (no `clients` is injected). The named profile
  `operator` does not exist, so `boto3.Session` raises `ProfileNotFound`, a `BotoCoreError`, which `main` turns into
  "an AWS call failed" and exit 1. The test cannot tell "not confirmed: nothing done" from "the run started and its
  first AWS call failed". So the property the item names, the owner's typed confirmation, is not pinned: a redrive
  that ignored the owner's "no" would pass.
- **What to fix (tests first):**
  - Inject `clients=` as a recorder that fails the test if called. Assert that with `no` it is never called, that the
    exit is 1, and that stderr says `not confirmed: nothing done` (capsys).
  - Add the other side: with `redrive` typed, and the moto world as `clients`, the run goes on to the report.
  - Pinning `--profile` as required (argparse exit 2 without it) would cover the third part of the owner's guard.
- **real_path, not_tautology, stable_3x, runs_in_gate (true).** The real `main`, literals, a stable run, in the
  testpaths.
