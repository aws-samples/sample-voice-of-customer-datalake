---
item: 7.584.00
test: voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_declared_gap_is_still_unproven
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_declared_gap_is_still_unproven
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 58 tree (87e705c50b340f4664233ffac52dda7db33f68ae: ad1817090 with the landing
fix staged), the gate's own pinned command. The author's tree was not edited.

## Break

Home declares as a known gap a read (`GET /projects`) that is in none of item 1's unproven tables. In the scratch tree:

```diff
--- a/voc-datalake/frontend/e2e/lib/workspaceTabs.json
+++ b/voc-datalake/frontend/e2e/lib/workspaceTabs.json
@@ -26,2 +26,3 @@
-          "GET /settings/my-briefing",
-          "GET /settings/my-briefing/brief"
+          "GET /settings/my-briefing",
+          "GET /settings/my-briefing/brief",
+          "GET /projects"
```

## Red

```
__________________ test_every_declared_gap_is_still_unproven ___________________
<scratch>/voc-datalake/lambda/api/test/test_workspace_tabs_covered.py:56: in test_every_declared_gap_is_still_unproven
    assert stale == []
E   AssertionError: assert ['Home: GET /projects'] == []
E     
E     Left contains one more item: 'Home: GET /projects'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_declared_gap_is_still_unproven
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_workspace_tabs_covered.py::test_every_declared_gap_is_still_unproven
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.89s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

## Reasons

- **tests_item**: the test pins one of the every-tab walk's rules, the one the break above breaks (home declares as a known gap a read (`GET /projects`) that is in none of item 1's unproven tables.).
- **real_path**: it drives the product's own code (workspaceTabs.json) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: `assert stale == []` fails: it holds `'Home: GET /projects'`.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
