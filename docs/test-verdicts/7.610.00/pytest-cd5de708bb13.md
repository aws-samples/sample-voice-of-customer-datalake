---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_opening_plugin_cap.py::test_plugin_records_past_their_page_cap_stop_the_plugins_route_by_their_own_name
digest: 277a8e051768870d16008b9dd3a0105b11f9bf34948db4314df03e7d3f945a11
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening_plugin_cap.py::test_plugin_records_past_their_page_cap_stop_the_plugins_route_by_their_own_name
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the route's stop named as none recorded In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -153,1 +153,1 @@
-        return {'route': 'plugins', 'status': 'stopped', 'reason': stopped.reason}
+        return {'route': 'plugins', 'status': 'stopped', 'reason': PLUGINS_NOT_RECORDED}
```

## Red

```
_ test_plugin_records_past_their_page_cap_stop_the_plugins_route_by_their_own_name _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_plugin_cap.py:29: in test_plugin_records_past_their_page_cap_stop_the_plugins_route_by_their_own_name
    assert (answer.get('reason'), answer.get('stopped_at')) == ('plugin_page_cap_reached', 'plugins')
E   AssertionError: assert ('plugins_not...d', 'plugins') == ('plugin_page...d', 'plugins')
E     
E     At index 0 diff: 'plugins_not_recorded' != 'plugin_page_cap_reached'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_plugin_cap.py::test_plugin_records_past_their_page_cap_stop_the_plugins_route_by_their_own_name
============================== 1 failed in 1.64s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening_plugin_cap.py::test_plugin_records_past_their_page_cap_stop_the_plugins_route_by_their_own_name
============================== 1 passed in 1.64s ===============================
```

```
============================== 1 passed in 1.65s ===============================
```

```
============================== 1 passed in 1.62s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the route's stop named as none recorded).
- **real_path**: it drives the product's own code (migrate_opening.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ('plugins_not...d', 'plugins') == ('plugin_page...d', 'plugins'))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
