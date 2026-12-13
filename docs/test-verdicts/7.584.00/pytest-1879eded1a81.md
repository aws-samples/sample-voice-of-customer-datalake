---
item: 7.584.00
test: voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_route_a_shared_tab_reads_is_proven_or_a_declared_gap
digest: 1b1d4e3ea0e32bdfc6ada2cdc0d4c819aaf6ca7dcf8d06110c33a9a85bebd72d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's workspace-bounds proof, its step 2: the every-tab walk.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_route_a_shared_tab_reads_is_proven_or_a_declared_gap
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

The Leadership tab (mock `shared`, so skipped on the mock) reads a route no two-workspace case proves and no gap declares. In the scratch tree:

```diff
--- a/voc-datalake/frontend/e2e/lib/workspaceTabs.json
+++ b/voc-datalake/frontend/e2e/lib/workspaceTabs.json
@@ -338,1 +338,2 @@
-        "GET /metrics/adoption"
+        "GET /metrics/adoption",
+        "GET /metrics/adoption/by-person"
```

## Red

```
_______ test_every_route_a_shared_tab_reads_is_proven_or_a_declared_gap ________
<scratch>/voc-datalake/lambda/api/test/test_workspace_tabs_covered.py:51: in test_every_route_a_shared_tab_reads_is_proven_or_a_declared_gap
    assert unproven == []
E   AssertionError: assert ['Leadership:...on/by-person'] == []
E     
E     Left contains one more item: 'Leadership: GET /metrics/adoption/by-person'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_route_a_shared_tab_reads_is_proven_or_a_declared_gap
============================== 1 failed in 0.54s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_route_a_shared_tab_reads_is_proven_or_a_declared_gap
============================== 1 passed in 1.25s ===============================
```

```
============================== 1 passed in 0.79s ===============================
```

```
============================== 1 passed in 0.50s ===============================
```

## Reasons

- **tests_item**: the test pins one of the every-tab walk's rules, the one the break above breaks (the Leadership tab (mock `shared`, so skipped on the mock) reads a route no two-workspace case proves and no gap declares.).
- **real_path**: it drives the product's own code (workspaceTabs.json) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert unproven == []` fails: it holds `'Leadership: GET /metrics/adoption/by-person'`.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
