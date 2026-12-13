---
item: 7.576.00
test: voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-off]
digest: ab2f147c1f6f2441e111eb217d8cf3306e7be0b2828860bf1bbe5ed2d28e839b
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 0ed0a38e1
tree: 11802946e7cd315e53cf9590c7c39af2622ad15f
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-off]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 55 tree (018f9f964, 1538fac19), the gate's own pinned command. The author's tree was not edited.

## Break

The fix's new call is removed, so a default-slugged write the rule lets through while the move cannot be told goes on instead of being the retryable 503. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/project_request_scope.py
+++ b/voc-datalake/lambda/shared/project_request_scope.py
@@ -239,1 +239,1 @@
-        deployment_freeze.refuse_while_the_move_is_unknown(state)
+        pass  # voc-eval2 break
```

## Red

```
_____ test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-off] ______
<scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py:159: in test_the_banner_and_the_refusal_are_one_rule
    assert (refused, shown, rule) == (written, expected, expected), (slug, ws)
E   AssertionError: ('default', 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7DA')
E   assert (False, False, False) == ('retry', False, False)
E     
E     At index 0 diff: False != 'retry'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-off]
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_route_split_switch.py::test_the_banner_and_the_refusal_are_one_rule[unreadable-switch-off]
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

```
============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: the test pins one of the fix's rules, the one the break above breaks (the fix's new call is removed, so a default-slugged write the rule lets through while the move cannot be told goes on instead of being the retryable 503.).
- **real_path**: it drives the product's own code (project_request_scope.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above (the fix's own change put back) it fails at its own assertion: `assert (refused, shown, rule) == (written, expected, expected)` fails for ('default', DEFAULT_WS): refused is False, while written is 'retry' (UNREADABLE mark, expected False).
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 11802946 at 0ed0a38e1 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
