---
item: 7.367.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_other_tokens_already_in_default_are_never_overwritten
digest: 26753e06d961ac056a29499be9b96a2fb849312d497c1d862f45c4390afcc9f1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the design-tool tokens: a new operator step, `scripts/workspaces/migrate_copy.py design-tools`, no change to the
product.
- The core stack's `DesignIntegrationsSecret` (read only) has its set `figma_token` / `github_token` (and no other
  key) copied to default's `/voc/ws/{d}/credentials/_design_tools` through `save_design_tools`, under the core key.
- It compares first: equal writes nothing, nothing there is written whole (one put), and anything else, a part of
  the deployment's tokens included, stops the step (`design_tools_differs`), nothing overwritten. Tokens over one
  parameter's 4096 bytes refuse the step and the dry run before anything is written.
- Counts and a keyed digest only, never a value; one hold of the migration lock; the run's record is its audit.
- The plugins step's wiring is factored (`core_key`, `read_secret`), behaviour unchanged.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_other_tokens_already_in_default_are_never_overwritten
```

Every run below is this command, run from the root of a scratch tree checked out at f926448db (voc-lead's train 9 in voc-mp-work, carrying 64e37484d as 7.367.00, nothing unstaged). `-c`, `--rootdir` and the node id point
into that tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's
tree was not edited.

## Break

Design tokens default already holds (not the migration's own) are overwritten instead of stopping the step.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1511,7 +1511,7 @@
         return PUT, there
     recorded = migration_digests(_step_rows(store, ws, DESIGN_TOOLS_RECORD_SK),
                                  single=DESIGN_TOOLS).get(DESIGN_TOOLS, frozenset())
-    if not is_ours(store.migration_key(ws, False), there, recorded):
+    if False and not is_ours(store.migration_key(ws, False), there, recorded):  # voc-eval break
         raise copier.FamilyDiffers(DESIGN_TOOLS)
     if not tokens:
         return CLEAR, there
```

## Red

```
__________ test_other_tokens_already_in_default_are_never_overwritten __________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:149: in test_other_tokens_already_in_default_are_never_overwritten
    assert _tokens(deployment) == {'figma_token': 'theirs'}
E   AssertionError: assert {'figma_token...github-token'} == {'figma_token': 'theirs'}
E     
E     Differing items:
E     {'figma_token': 'example-figma-token-0123'} != {'figma_token': 'theirs'}
E     Left contains 1 more item:
E     {'github_token': 'example-github-token'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_other_tokens_already_in_default_are_never_overwritten
============================== 1 failed in 1.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_other_tokens_already_in_default_are_never_overwritten
============================== 1 passed in 1.71s ===============================
```

```
============================== 1 passed in 1.54s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

## Reasons

- **tests_item**: default's own Figma token stays as it was.
- **real_path**: the script's own `design-tools` step (`STEP_RUNS`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager (the core stack's design secret and key), so its own read, compare, write and record run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected tokens, parameter and report fields are the test's literals or the parameter read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.367.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named (the plugins and design-tools steps held at their edges, and M2h2's merge). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.367.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times); the same rule broken at its current place is red at the test's own assertion. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
