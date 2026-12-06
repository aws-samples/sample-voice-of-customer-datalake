---
item: 7.367.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
```

Every run below is this command, run from the root of a scratch tree checked out at f926448db (voc-lead's train 9 in voc-mp-work, carrying 64e37484d as 7.367.00, nothing unstaged). `-c`, `--rootdir` and the node id point
into that tree (`<scratch>`), and `-rA` was added to show the passing line. Interpreter: CPython 3.15.2. The author's
tree was not edited.

## Break

The step's size check is made against no tokens. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -626,1 +626,1 @@
-        checked_credentials('design-tool', tokens)  # before anything is written, the dry run too
+        checked_credentials('design-tool', {})  # before anything is written, the dry run too
```

## Red

```
____ test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing _____
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:185: in test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
    report = _run(script, too_large.store)
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py:67: in _run
    return script.STEP_RUNS['design-tools'](store, lambda: {'status': 'ready', 'checks': []}, apply=apply,
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:631: in design_tools_step
    return _recorded(store, holder, report, lambda: _copy_design_tools(store, found, tokens, holder, report, now))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:288: in _recorded
    result = {**work(), 'operator': operator}
                ^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:631: in <lambda>
    return _recorded(store, holder, report, lambda: _copy_design_tools(store, found, tokens, holder, report, now))
                                                    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:655: in _copy_design_tools
    _held_for_a_page(store, holder, copy, lock)
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:330: in _held_for_a_page
    return work()
           ^^^^^^
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:645: in copy
    store.save_design_tools(ws, there, tokens)
<scratch>/voc-datalake/scripts/workspaces/migrate_copy.py:1166: in <lambda>
    save_design_tools=lambda ws, there, tokens: save_design_tools(aws.client('ssm'), parameters, ws, stored=there,
<scratch>/voc-datalake/lambda/shared/workspace_credentials.py:118: in save_design_tools
    value = checked_credentials('design-tool', values)
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
<scratch>/voc-datalake/lambda/shared/workspace_credentials.py:178: in checked_credentials
    raise ValidationError(
E   shared.exceptions.ValidationError: The design-tool credentials of this workspace would take 5019 bytes, over the 4096-byte limit of one stored value. Shorten or remove some values and retry.
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
============================== 1 failed in 1.45s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_design_tools.py::test_tokens_a_workspace_cannot_hold_refuse_the_step_and_write_nothing
============================== 1 passed in 1.29s ===============================
```

```
============================== 1 passed in 1.15s ===============================
```

```
============================== 1 passed in 1.13s ===============================
```

## Reasons

- **tests_item**: tokens over one parameter's 4096 bytes refuse the step (`design_tools_refused`) and nothing is written.
- **real_path**: the script's own `design-tools` step (`STEP_RUNS`) through its own boto3 wiring (`store_for`) over moto's DynamoDB, KMS, SSM and Secrets Manager (the core stack's design secret and key), so its own read, compare, write and record run.
- **fails_on_break**: with the break above, the test is red at its own check (Red), not at its assertion: the step refuses nothing, so the write reaches `save_design_tools`, whose own size check raises a `ValidationError` out of the step instead of the step's `design_tools_refused`. That second wall keeps the parameter unwritten; the test still fails when the step's own refusal goes, which is what it pins.
- **not_tautology**: the expected tokens, parameter and report fields are the test's literals or the parameter read back from moto, not values the step computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
