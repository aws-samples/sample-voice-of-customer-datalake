---
item: 7.610.00
test: voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_an_unreadable_freeze_is_counted_once_for_the_consent_it_refuses
digest: da23e380ae7ec7c92e1577de6d74c611012ce9055121fcb285d1a5e20b4d4eaa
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_an_unreadable_freeze_is_counted_once_for_the_consent_it_refuses
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a pre-check that counts the unreadable freeze a second time In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
@@ -137,3 +137,4 @@
-    state = deployment_freeze.move_state()
-    if state is not None and not state.frozen:
-        return None
+    deployment_freeze.refusal(None)
+    state = deployment_freeze.move_state()
+    if state is not None and not state.frozen:
+        return None
```

## Red

```
_____ test_an_unreadable_freeze_is_counted_once_for_the_consent_it_refuses _____
<scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py:80: in test_an_unreadable_freeze_is_counted_once_for_the_consent_it_refuses
    assert (status, len(unreadable)) == (503, 1)
E   assert (503, 2) == (503, 1)
E     
E     At index 1 diff: 2 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_an_unreadable_freeze_is_counted_once_for_the_consent_it_refuses
============================== 1 failed in 2.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_an_unreadable_freeze_is_counted_once_for_the_consent_it_refuses
============================== 1 passed in 2.50s ===============================
```

```
============================== 1 passed in 2.39s ===============================
```

```
============================== 1 passed in 2.32s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a pre-check that counts the unreadable freeze a second time).
- **real_path**: it drives the product's own code (mcp_oauth_consent_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (503, 2) == (503, 1))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
