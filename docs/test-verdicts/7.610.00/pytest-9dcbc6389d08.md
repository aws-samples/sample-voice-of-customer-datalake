---
item: 7.610.00
test: voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_a_consent_the_handler_lets_through_logs_and_counts_no_refusal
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_a_consent_the_handler_lets_through_logs_and_counts_no_refusal
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the pre-check back to ea71eba56's refusal(None), which logs and counts In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
@@ -137,3 +137,2 @@
-    state = deployment_freeze.move_state()
-    if state is not None and not state.frozen:
-        return None
+    if deployment_freeze.refusal(None) is None:
+        return None
```

## Red

```
______ test_a_consent_the_handler_lets_through_logs_and_counts_no_refusal ______
<scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py:71: in test_a_consent_the_handler_lets_through_logs_and_counts_no_refusal
    assert _consent_as_the_freeze_turns_unreadable(oauth, freeze) == (200, [], 2)
E   AssertionError: assert (200, [('Depl... 'write')], 2) == (200, [], 2)
E     
E     At index 1 diff: [('DeploymentFreezeUnreadable', 'write')] != []
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_a_consent_the_handler_lets_through_logs_and_counts_no_refusal
============================== 1 failed in 2.46s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_a_consent_the_handler_lets_through_logs_and_counts_no_refusal
============================== 1 passed in 2.47s ===============================
```

```
============================== 1 passed in 2.43s ===============================
```

```
============================== 1 passed in 2.47s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the pre-check back to ea71eba56's refusal(None), which logs and counts).
- **real_path**: it drives the product's own code (mcp_oauth_consent_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert (200, [('Depl... 'write')], 2) == (200, [], 2))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
