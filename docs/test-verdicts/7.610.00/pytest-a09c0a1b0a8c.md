---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]
digest: 6ab72262cfdbbf31fb8662058366e3155ee1cf61a855c0ec68317b343f343583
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]'
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the harness hands its tool server no reads In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/main.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/main.py
@@ -650,2 +650,2 @@
-    if context.gate_read_refused or context.findings_pages:
-        tool_env[READS_ENV] = json.dumps(reads_state(context))
+    if False:
+        tool_env[READS_ENV] = json.dumps(reads_state(context))
```

## Red

```
_ test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint] _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py:546: in test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server
    assert carried == ('the run holds more than 2000 findings shards at this commit', 2, {1})
E   AssertionError: assert ('', 0, set()) == ('the run hol...mmit', 2, {1})
E     
E     At index 0 diff: '' != 'the run holds more than 2000 findings shards at this commit'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_harness_main.py::test_a_final_gos_refused_read_on_the_cli_reaches_its_continuations_tool_server[checkpoint]
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 1.20s ===============================
```

```
============================== 1 passed in 1.16s ===============================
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
