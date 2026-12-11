---
item: 7.367.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_the_tokens_go_to_defaults_design_tools_parameter
digest: 002c3153fc612c223aee333de83fd3c43923e5d34e34065b17261aefb490ad0d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_the_tokens_go_to_defaults_design_tools_parameter
```

Every run below is this command, run from the root of a scratch tree checked out at f926448db (voc-lead's train 9 in voc-mp-work, carrying 64e37484d as 7.367.00, nothing unstaged). `-c`, `--rootdir` and the node id point
into that tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's
tree was not edited.

## Break

The design-tool tokens are never written to default: the put is dropped while the copy is still counted as written.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1356,8 +1356,7 @@
             if store.delta:  # before the put: a later pass knows it is the migration's
                 store.put_checkpoint({**record, 'done': False, 'targets': {one.family: digest}, **kept,
                                       **({CLEARED: cleared} if cleared else {}), 'at': now().isoformat()}, ())
-            one.save()
-            written.append(True)
+            written.append(True)  # voc-eval break
         elif verdict == CLEAR:  # before the delete: the record names what default held
             cleared[one.family] = copier.keyed_digest(store.migration_key(ws, False), copier.canonical(held))
             store.put_checkpoint({**record, 'done': False, CLEARED: cleared, **kept, 'at': now().isoformat()}, ())
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py F      [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:93: in test_the_tokens_go_to_defaults_design_tools_parameter
E   AssertionError: assert None == {'figma_token': 'example-figma-token-0123', 'github_token': 'example-github-token'}
E    +  where None = _tokens(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xf69838586ae0>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xf698338afe00>))
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_the_tokens_go_to_defaults_design_tools_parameter
========================= 1 failed, 1 warning in 1.23s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py .      [100%]
========================= 1 passed, 1 warning in 1.16s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py .      [100%]
========================= 1 passed, 1 warning in 1.17s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py .      [100%]
========================= 1 passed, 1 warning in 1.14s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: the deployment's two set tokens land in default's `_design_tools` parameter, exactly.
- **real_path**: the script's own `design-tools` step (`STEP_RUNS`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager (the core stack's design secret and key), so its own read, compare, write and record run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected tokens, parameter and report fields are the test's literals or the parameter read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/243 on voc-lead's train 14 (at 98abe1c11) as 7.367.00, for its own evaluator, whose session was not running: a later carry edited this test's file or its chain, which moved its digest, and rewrote the lines the earlier Break named (the plugins and design-tools steps held at their edges, and M2h2's merge). The Break above is the earlier verdict's own wall, refitted to the lines as they are now; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.367.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.367.00, as (A): train 47's carry of this entry was reverted with its support-change record, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times). The Break is that rule broken at its current place; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
