---
item: 7.617.00
test: voc-datalake/lambda/shared/test/test_agents_on.py::test_nothing_here_ever_deletes_a_row
digest: 6b6755369adc17fec529eba1e64c0b37fdef9880c83a431e8ffbb74bd428cfa5
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g
sha: 243444ff4c3751aeb0bdd501a5eb4e780fb693d0
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_agents_on.py::test_nothing_here_ever_deletes_a_row
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (243444ff4 with the readiness fix v2 and W1a applied, unstaged) at 243444ff4c3751aeb0bdd501a5eb4e780fb693d0 (tree bdd6e0f8), the gate's own pinned command. The author's tree was not edited.

## Break

Marking a workspace writes nothing to the registry. In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/agents_on.py
+++ b/voc-datalake/lambda/shared/agents_on.py
@@ -39,1 +39,1 @@
-    table.put_item(Item={**registry_key(ws), 'workspace_id': ws, 'since': now_iso})
+    pass
```

## Red

```
_____________________ test_nothing_here_ever_deletes_a_row _____________________
<scratch>/voc-datalake/lambda/shared/test/test_agents_on.py:71: in test_nothing_here_ever_deletes_a_row
    assert len(table.scan()['Items']) == 2
E   AssertionError: assert 1 == 2
E    +  where 1 = len([{'pk': 'AGENTS_ON', 'sk': 'CURSOR'}])
FAILED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_nothing_here_ever_deletes_a_row
============================== 1 failed in 1.52s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_agents_on.py::test_nothing_here_ever_deletes_a_row
============================== 1 passed in 1.51s ===============================
```

```
============================== 1 passed in 1.50s ===============================
```

```
============================== 1 passed in 1.60s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.617.00 (a workspace's product agents run in it)'s rules, the one the break above breaks (marking a workspace writes nothing to the registry).
- **real_path**: it drives the product's own code (agents_on.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
