---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_bad_argument_or_a_failed_store_is_no_refusal_kept
digest: d7133a8bfb9701b215593bbf474c24effb27069e5cf5ad8d66735c05744e4327
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 82a246a34273c7d7828e0f5302f75ea0e30a893a
tree: d1145a68a23445fe17ba1ab99e5862d808ddbcf9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_bad_argument_or_a_failed_store_is_no_refusal_kept
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

any error kept as a refusal In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -467,2 +467,2 @@
-    except ReadRefused as refused:
-        context.gate_read_refused = str(refused)[:MAX_REFUSAL]
+    except Exception as refused:
+        context.gate_read_refused = str(refused)[:MAX_REFUSAL]
```

## Red

```
___________ test_a_bad_argument_or_a_failed_store_is_no_refusal_kept ___________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:443: in test_a_bad_argument_or_a_failed_store_is_no_refusal_kept
    assert 'read them with read_findings first' in _go(w).text
E   AssertionError: assert 'read them with read_findings first' in 'write_gate_record refused: a GO rests on every read, and one was refused: the store timed out on ws/default/runs/01JD...mmits/cccccccccccccccccccccccccccccccccccccccc/src/attempt-1/review.jsonl Write NO-GO quoting that refusal, and finish'
E    +  where 'write_gate_record refused: a GO rests on every read, and one was refused: the store timed out on ws/default/runs/01JD...mmits/cccccccccccccccccccccccccccccccccccccccc/src/attempt-1/review.jsonl Write NO-GO quoting that refusal, and finish' = ToolResult(text='write_gate_record refused: a GO rests on every read, and one was refused: the store timed out on ws/d...1/review.jsonl Write NO-GO quoting that refusal, and finish', error=True, finished=None, checkpoint=None, paused=False).text
E    +    where ToolResult(text='write_gate_record refused: a GO rests on every read, and one was refused: the store timed out on ws/d...1/review.jsonl Write NO-GO quoting that refusal, and finish', error=True, finished=None, checkpoint=None, paused=False) = _go(World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='final-go-9', task_id='t...ad_argument_or_a_faile0/repo', home='/mnt/nvme/quick/pytest-of-quick/pytest-3401/test_a_bad_argument_or_a_faile0/home'))
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_bad_argument_or_a_failed_store_is_no_refusal_kept
============================== 1 failed in 0.75s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_a_bad_argument_or_a_failed_store_is_no_refusal_kept
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (any error kept as a refusal).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert 'read them with read_findings first' in 'write_gate_record refused: a GO rests on every read, and one was refused: the store ti)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree d1145a68 at 82a246a34273c7d7828e0f5302f75ea0e30a893a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
