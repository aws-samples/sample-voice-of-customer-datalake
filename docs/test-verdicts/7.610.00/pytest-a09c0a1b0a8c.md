---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]
digest: a6deabd0e6c6f379624812de4c69f8081a67ee0d4f4c06168d0f9494b69256c3
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 12f9613e8d27930df7165dd2accf0b2865e263e1
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the harness hands its tool server no reads In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/main.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/main.py
@@ -650,1 +650,1 @@
-    if context.gate_read_refused or context.gate_record_go or context.findings_pages:
+    if False:  # voc-eval2 break
```

## Red

```
_ test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py:549: in test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server
    assert carried == ('the run holds more than 2000 findings shards at this commit', 2, {1}, record)
E   AssertionError: assert ('', 0, set(), '') == ('the run hol.../record.json')
E     
E     At index 0 diff: '' != 'the run holds more than 2000 findings shards at this commit'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]
============================== 1 failed in 1.15s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 1.09s ===============================
```

```
============================== 1 passed in 1.11s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the harness hands its tool server no reads).
- **real_path**: it drives the product's own code (main.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ('', 0, set()) == ('the run hol...mmit', 2, {1}))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 46489e50f90811404f99f38f46b82e12312cf818: the Break above is the earlier one's rule on the code as 462e139dc left it (the harness hands its tool server no reads at all, the condition now naming the GO record too); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 8fe7cd1c at 12f9613e8d27930df7165dd2accf0b2865e263e1 with voc-mp-e's 2713e4530 applied, unstaged (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
