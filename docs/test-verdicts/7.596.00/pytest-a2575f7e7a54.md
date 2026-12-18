---
item: 7.596.00
test: voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intakes_function_and_queue_share_the_base_name_the_stack_gives_them
digest: 61cdb40959b0e3adb585ab0c338dee90cf5bd023241eaca315fcdbdcc192e246
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 2 (12-14, "Yes, all four"): M1, run again by M3 under its freeze, no longer counts the queue of an email intake that holds its own mail, so that mail no longer makes run…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intakes_function_and_queue_share_the_base_name_the_stack_gives_them
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 63's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3659d1933.

## Break

Lib/stacks/ingestion-stack.ts names the intake's queue from another base than its function.

```diff
diff --git a/voc-datalake/lib/stacks/ingestion-stack.ts b/voc-datalake/lib/stacks/ingestion-stack.ts
--- a/voc-datalake/lib/stacks/ingestion-stack.ts
+++ b/voc-datalake/lib/stacks/ingestion-stack.ts
@@ -248,7 +248,7 @@
       ...deps, config, processingQueue: this.processingQueue, denyInsecureTransport,
       names: {
         bucket: this.uniqueDnsName('voc-inbound-email'),
-        queue: this.uniqueName('voc-email-intake'),
+        queue: this.uniqueName('voc-email-intake-queue'), // voc-eval break
         dlq: this.uniqueName(EMAIL_INTAKE_DLQ_BASE_NAME),
         functionName: this.uniqueName('voc-email-intake'),
         logGroup: this.uniqueName('/aws/lambda/voc-email-intake'),
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py F    [100%]
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py:145: in test_the_intakes_function_and_queue_share_the_base_name_the_stack_gives_them
E   AssertionError: assert {('functionNa...mail-intake')} <= {('functionNa...ntake-queue')}
E     
E     Extra items in the left set:
E     ('queue', 'voc-email-intake')
FAILED voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py::test_the_intakes_function_and_queue_share_the_base_name_the_stack_gives_them
========================= 1 failed, 1 warning in 0.41s =========================
```

## Green

After `ingestion-stack.ts` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_held_intake.py .    [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

## Reasons

- **Tests the item.** The intakes function and queue share the base name the stack gives them.
- **Real path.** Drives M1's real script (scripts/workspaces/migrate_default.py, loaded as the operator runs it) and this checkout's package.json.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (lib/stacks/ingestion-stack.ts names the intake's queue from another base than its function), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 63 as 7.596.00 (at 3659d1933, tree 0201ea9e), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
- **Judged again** by voc-eval/248 on voc-lead's train carry of voc-mp-d's run-row pair (at 3be05141f, tree 18f39dda), for its own evaluator, voc-eval2: train carry of voc-mp-d's run-row pair edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train carry of 7.613.00 (at ab80989d4, tree 739adfa8): train carry of 7.613.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
