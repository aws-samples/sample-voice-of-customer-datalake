---
item: 7.525.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_default_with_no_name_stops_before_any_write
digest: c5460a556debf87995bde879068ce90a1202d35a77b865f431090cc69d864238
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3's cut-over, M3-5: the opening (7.525.00), and the three fixes its carries named: its steps in
order (the routes, the counters, the last check, open writes, then the close handed the check's answer), every page
renewing the run's hold, each stop named with its step, an injected step's own reason kept in the run's report and
record, an owner who left default leaving their agents off.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_default_with_no_name_stops_before_any_write
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 38 tree (ecf475a6b), nothing unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The routes run before default's name is read. (voc-eval2's own break: none of voc-eval3's turned this test red at its own assertion.) In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -137,8 +137,8 @@
-        listing = cutover.listing_key_held(steps.store, default)   # before any write (round 1's S-1)
-        if 'pk' not in listing:
-            return dict(listing)
-        key = steps.key(default)
-        for name in ROUTES:
-            routed = _route(steps, name, default, key, guard)
-            if routed.get('status') != 'ready':
-                return _stop(routed.get('reason'), name)
+        key = steps.key(default)
+        for name in ROUTES:
+            routed = _route(steps, name, default, key, guard)
+            if routed.get('status') != 'ready':
+                return _stop(routed.get('reason'), name)
+        listing = cutover.listing_key_held(steps.store, default)   # before any write (round 1's S-1)
+        if 'pk' not in listing:
+            return dict(listing)
```

## Red

```
______________ test_a_default_with_no_name_stops_before_any_write ______________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:167: in test_a_default_with_no_name_stops_before_any_write
    assert _steps_run(steps) == ['listing-name']   # no route, nothing written
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert ['tokens', 'v...w-links', ...] == ['listing-name']
E     
E     At index 0 diff: 'tokens' != 'listing-name'
E     Left contains 6 more items, first extra item: 'voice-sessions'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_default_with_no_name_stops_before_any_write
============================== 1 failed in 0.48s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_a_default_with_no_name_stops_before_any_write
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: with no name for default the opening refuses `default_name_unread` at the close, nothing but the name read run.
- **real_path**: the cut-over's own opening (`scripts/workspaces/migrate_opening.py`, `migrate_cutover.py`) and its steps, on its injected stand-ins or moto as each test runs them.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
