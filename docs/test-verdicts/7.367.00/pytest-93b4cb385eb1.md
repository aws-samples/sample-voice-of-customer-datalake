---
item: 7.367.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
```

Every run below is this command, run from the root of a scratch tree checked out at f926448db (voc-lead's train 9 in voc-mp-work, carrying 64e37484d as 7.367.00, nothing unstaged). `-c`, `--rootdir` and the node id point
into that tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's
tree was not edited.

## Break

Tokens a workspace cannot hold are refused under another reason (`design_tools_differs`), so the operator is told default holds other tokens.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1477,7 +1477,7 @@
     try:
         checked_credentials(DESIGN_TOOLS_CREDENTIALS, tokens)  # before anything is written, the dry run too
     except ValidationError:
-        return report(m1.REFUSED, reason=DESIGN_TOOLS_REFUSED, workspace_id=found)
+        return report(m1.REFUSED, reason=DESIGN_TOOLS_DIFFERS, workspace_id=found)
     if not apply:
         try:
             verdict, _held = _design_tools_to_write(store, found, store.default_design_tools(found), tokens)
```

## Red

```
____ test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:187: in test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
    assert (report.get('reason'), _tokens(too_large)) == ('design_tools_refused', None)
E   AssertionError: assert ('design_tools_differs', None) == ('design_tools_refused', None)
E     
E     At index 0 diff: 'design_tools_differs' != 'design_tools_refused'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
============================== 1 failed in 1.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
============================== 1 passed in 1.48s ===============================
```

```
============================== 1 passed in 1.61s ===============================
```

```
============================== 1 passed in 1.75s ===============================
```

## Reasons

- **tests_item**: tokens over one parameter's 4096 bytes refuse the step (`design_tools_refused`) and nothing is written.
- **real_path**: the script's own `design-tools` step (`STEP_RUNS`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager (the core stack's design secret and key), so its own read, compare, write and record run.
- **fails_on_break**: with the break above, the test is red at its own check (Red), not at its assertion: the step refuses nothing, so the write reaches `save_design_tools`, whose own size check raises a `ValidationError` out of the step instead of the step's `design_tools_refused`. That second wall keeps the parameter unwritten; the test still fails when the step's own refusal goes, which is what it pins.
- **not_tautology**: the expected tokens, parameter and report fields are the test's literals or the parameter read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.367.00, for its own evaluator, whose session was not running: a later carry edited this test's file, which moved its digest, and rewrote the line the earlier Break named. With that check emptied the save's own size check now refuses inside the step (a second wall), so the Break above is the step's refusal named as another reason: the test still fails at its own assertion. The Red and Green are this run's; the Item, Command and Reasons are the earlier verdict's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.367.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
