---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_opening_reads_defaults_plugins_from_the_run_records_when_asked
digest: dc57e2caa9ccc14455046140a9802c48cfb77d857430a4b1609375e72642e554
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_opening_reads_defaults_plugins_from_the_run_records_when_asked
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The plugins are remembered from the first read instead of read each time the route runs, so the delta's plugin_b recorded after the first ask is never seen (None both times). In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_wiring.py b/voc-datalake/scripts/workspaces/migration_wiring.py
--- a/voc-datalake/scripts/workspaces/migration_wiring.py
+++ b/voc-datalake/scripts/workspaces/migration_wiring.py
@@ -96,7 +96,7 @@
 
 def plugins_for(aggregates: Any) -> Callable[[str], list[str] | None]:
     """``OpeningSteps.plugins``: default's plugins (``enabled_plugins``), read when the route runs."""
-    return lambda default: enabled_plugins(aggregates, default)
+    return lambda default, _seen={}: _seen.setdefault(default, enabled_plugins(aggregates, default))  # voc-eval2 break
 
 
 def _plugin_list(enabled: object) -> list[str] | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py F               [100%]
voc-datalake/lambda/shared/test/test_migration_wiring.py:205: in test_the_opening_reads_defaults_plugins_from_the_run_records_when_asked
E   AssertionError: assert (None, None) == (None, ['plugin_b'])
E     
E     At index 1 diff: None != ['plugin_b']
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_wiring.py::test_the_opening_reads_defaults_plugins_from_the_run_records_when_asked
========================= 1 failed, 1 warning in 0.59s =========================
```

## Green

After `migration_wiring.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py .               [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py .               [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_wiring.py .               [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the plugins are remembered from the first read instead of read each time the route runs, so the delta's plugin_b recorded after the first ask is never seen (None both times).).
- **real_path**: it drives the product's own code (migration_wiring.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (before, steps.plugins(DEFAULT)) == (None, ['plugin_b'])  (in the test function itself)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 46489e50f, tree 2f0adac5), for its own evaluator, voc-eval2: train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
