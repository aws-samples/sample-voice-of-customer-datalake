---
item: 7.367.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_the_tokens_go_to_defaults_design_tools_parameter
digest: 0e25e84d6cd1bfc6f44ef38ad00d7dc5e7a6892f10220b7c75826eacc8a43bcf
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: f926448db
tree: 72706d64348afb92514d4d21b027380eda0b4823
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

The tokens are never written to default. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -645,2 +645,1 @@
-            store.save_design_tools(ws, there, tokens)
-            written.append(True)
+            written.append(True)
```

## Red

```
____________ test_the_tokens_go_to_defaults_design_tools_parameter _____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:93: in test_the_tokens_go_to_defaults_design_tools_parameter
    assert _tokens(deployment) == TOKENS
E   AssertionError: assert None == {'figma_token': 'example-figma-token-0123', 'github_token': 'example-github-token'}
E    +  where None = _tokens(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xef1d4f3337f0>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xef1d4f63c2f0>))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_the_tokens_go_to_defaults_design_tools_parameter
============================== 1 failed in 1.17s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_the_tokens_go_to_defaults_design_tools_parameter
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.45s ===============================
```

```
============================== 1 passed in 1.32s ===============================
```

## Reasons

- **tests_item**: the deployment's two set tokens land in default's `_design_tools` parameter, exactly.
- **real_path**: the script's own `design-tools` step (`STEP_RUNS`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager (the core stack's design secret and key), so its own read, compare, write and record run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected tokens, parameter and report fields are the test's literals or the parameter read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
