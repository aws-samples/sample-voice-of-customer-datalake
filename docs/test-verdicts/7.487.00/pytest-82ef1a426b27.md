---
item: 7.487.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_keeps_what_it_put_for_a_later_freeze
digest: e0433bd9b8a179daac9fe01f152bf6a972b53f08307160537a7858d0a0a67134
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-h
sha: 418943abe41baf53e2009c5e060f9aa5ea1e2d12
tree: 1dfa638498d0800f6fb9442287ce94c6e669bf9c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over's delta for the one-record steps (7.502.00): in M3's delta pass the plugins' and design tools'
settings the deployment changed since the migration copied them are put again over default's copy while that copy is
the migration's own (its keyed digest one the migration recorded, M2's or any delta pass's; each pass records what it
will put before it puts it); a put again cut short between a plugin's list and its credentials is finished by the
rerun or a later freeze. Every plugin is judged before any write, M2's step too, and the delta's dry run judges as its
apply. A copy another writer put stops the step (`plugin_differs`, `design_tools_differs`); the migration's copy
holding settings the deployment no longer holds stops it (`plugin_settings_gone`, `design_tools_gone`), default's
kept. Each pass writes its own record, M2's kept; digests only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_keeps_what_it_put_for_a_later_freeze
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 32 tree (07e3d7e4e with its staged landing fix, tree ef03e1280), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

(Refitted to the code as it is now, the same rule: 7.490.00 rewrote the rerun's record keeping: a rerun now keeps put_before too, so the done row's digests alone are no longer its only wall; both taken off, or the rerun's own read of its earlier record, the same rule.) A rerun of a finished pass drops its done row's digests. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 6c504dbd4..ca63fd6bd 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -913,10 +913,10 @@ def _judge_plugins(store: Store, ws: str, settings: Mapping[str, Mapping[str, An
     plan = _PluginPlan(prior={str(name): dict(digests) for name, digests in (this_pass.get('prior') or {}).items()},
                        # a rerun of a finished pass keeps what it put (its done row's digests) in its new pending row
                        targets={str(name): str(digest) for name, digest in
-                                {**(this_pass.get('digests') or {}), **(this_pass.get('targets') or {})}.items()},
+                                {**(this_pass.get('targets') or {})}.items()},  # voc-eval3 break
                        key_targets={str(name): dict(digests)
                                     for name, digests in (this_pass.get('key_targets') or {}).items()},
-                       put_before=put_before(this_pass))
+                       put_before={})  # voc-eval3 break: neither the done row's digests nor put_before
     strays = sorted(name for name in recorded if not is_valid_plugin_identifier(name))
     if strays:
         raise copier.FamilyDiffers(PLUGINS)  # named by the step: a stray name is never echoed into the report
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_______ test_a_finished_pass_rerun_keeps_what_it_put_for_a_later_freeze ________
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:314: in test_a_finished_pass_rerun_keeps_what_it_put_for_a_later_freeze
    _later_takes_the_newest_list(script, ios_copied, 'example-token-8901')
voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py:303: in _later_takes_the_newest_list
    assert (report['status'], report['plugins']['recopied']) == ('ready', 1)
E   AssertionError: assert ('refused', 0) == ('ready', 1)
E     
E     At index 0 diff: 'refused' != 'ready'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:195","message":"Default created for the migration","timestamp":"2026-12-09 12:00:00,500+0000","service":"test-shared","workspace_id":"ws_01M9DASFZHKJ4S2EM2377H44PC"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:195 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py::test_a_finished_pass_rerun_keeps_what_it_put_for_a_later_freeze
============================== 1 failed in 1.18s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.18s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.19s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_delta_settings.py .    [100%]

============================== 1 passed in 1.15s ===============================
```

## Reasons

- **tests_item**: a finished pass's rerun keeps what it put, so a later freeze takes the other plugin's put for the migration's.
- **real_path**: the migration copy's own plugins and design-tools steps (`scripts/workspaces/migrate_copy.py`, in M3's delta pass and as M2's) through the store's real wiring on moto (KMS, SSM, Secrets Manager, DynamoDB).
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: train 33's frozen sha (418943abe) with voc-lead's landing fix staged (tree 1dfa6384), taken for voc-eval2 (voc-lead's 09:2x ask): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
