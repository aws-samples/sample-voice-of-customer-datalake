---
item: 7.576.00
test: voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_malformed_mark_line_is_the_servers_and_said_once_per_container
digest: c220b3cf9a0d0bf776a97056bdce81602060777a8e5cf17249466251f389e3b8
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 1538fac19
tree: 018f9f964e279801064c592107dfb7b913108014
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.575.00's fix (7.576.00, voc-mp-d; the route split's slices A and B, docs/multi-workspace.md (e4)): a malformed cut-over mark whose log raises never changes the answer nor opens a write (the cache keeps the move, then logs through a closed path); a default shared stores' write while the move cannot be told is the retryable 503; the chat stream logs and counts a malformed mark once per container, as the server does.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_malformed_mark_line_is_the_servers_and_said_once_per_container
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (018f9f964, 1538fac19), the gate's own pinned command. The author's tree was not edited.

## Break

The stream's malformed-mark log line no longer matches the server's _MARK_MALFORMED word for word. In the scratch tree:

```diff
--- a/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
+++ b/voc-datalake/lambda/stream/src/assistant/runtime/deployment-freeze.ts
@@ -206,1 +206,1 @@
-  + "stores' writes are refused";
+  + "stores' writes are refused."; // voc-eval2 break
```

## Red

```
_ test_the_streams_malformed_mark_line_is_the_servers_and_said_once_per_container _
<scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py:109: in test_the_streams_malformed_mark_line_is_the_servers_and_said_once_per_container
    assert _text(source, 'MARK_MALFORMED_LINE') == deployment_freeze._MARK_MALFORMED
E   assert "The cut-over... are refused." == "The cut-over...s are refused"
E     
E     Skipping 99 identical leading characters in diff, use -v to show
E     - are refused
E     + are refused.
E     ?            +
FAILED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_malformed_mark_line_is_the_servers_and_said_once_per_container
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_plan_step_shared_rule.py::test_the_streams_malformed_mark_line_is_the_servers_and_said_once_per_container
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of the fix's rules, the one the break above breaks (the stream's malformed-mark log line no longer matches the server's _MARK_MALFORMED word for word.).
- **real_path**: it drives the product's own code (deployment-freeze.ts) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above (a break of the rule, where a plain revert would crash the test before its assertion) it fails at its own assertion: `assert _text(source, 'MARK_MALFORMED_LINE') == deployment_freeze._MARK_MALFORMED` fails: the stream's text has an extra trailing period.
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
