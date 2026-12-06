---
item: 7.367.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_a_key_that_is_no_design_tools_token_is_never_copied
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_a_key_that_is_no_design_tools_token_is_never_copied
```

Every run below is this command, run from the root of a scratch tree checked out at f926448db (voc-lead's train 9 in voc-mp-work, carrying 64e37484d as 7.367.00, nothing unstaged). `-c`, `--rootdir` and the node id point
into that tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's
tree was not edited.

## Break

Every set key of the design secret is taken as a token. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -610,1 +610,1 @@
-    return {key: value for key in DESIGN_TOKEN_KEYS if isinstance(value := secret.get(key), str) and value}
+    return {key: value for key, value in secret.items() if isinstance(value, str) and value}
```

## Red

```
___________ test_a_key_that_is_no_design_tools_token_is_never_copied ___________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:99: in test_a_key_that_is_no_design_tools_token_is_never_copied
    assert 'unrelated_key' not in (_tokens(deployment) or {})
E   AssertionError: assert 'unrelated_key' not in (({'figma_token': 'example-figma-token-0123', 'github_token': 'example-github-token', 'unrelated_key': 'never-copied'}))
E    +  where {'figma_token': 'example-figma-token-0123', 'github_token': 'example-github-token', 'unrelated_key': 'never-copied'} = _tokens(namespace(store=Store(default_holder=<function store_for.<locals>.<lambda> at 0xefc0faf2b740>, meta=<function store_fo...voc-workspaces'), aggregates=dynamodb.Table(name='voc-aggregates'), ssm=<botocore.client.SSM object at 0xefc0fb2382f0>))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_a_key_that_is_no_design_tools_token_is_never_copied
============================== 1 failed in 1.58s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_a_key_that_is_no_design_tools_token_is_never_copied
============================== 1 passed in 1.21s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

```
============================== 1 passed in 1.31s ===============================
```

## Reasons

- **tests_item**: the design secret's other key (`unrelated_key`) is never in default's parameter.
- **real_path**: the script's own `design-tools` step (`STEP_RUNS`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager (the core stack's design secret and key), so its own read, compare, write and record run.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected tokens, parameter and report fields are the test's literals or the parameter read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
