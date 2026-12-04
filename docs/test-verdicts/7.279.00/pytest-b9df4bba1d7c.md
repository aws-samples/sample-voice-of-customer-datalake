---
item: 7.279.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_write_tenets_refuses_a_summary_naming_a_commit_that_is_not_the_runs
digest: 5bad79f673cb4f8fcd21a7b3b295060e958ac24769fd946b74af1b088ab58dc5
verdict: ACCEPT
evaluator: voc-eval/198
author: voc-mp-c/author
sha: 8a248978c
tree: 402f5008dd7c58d5b7d6636cd0554f53739522c5
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The knowledge findings of the Mac's live run of 7.261.00, fixed: the mapper's skill (v5) writes a worked example only as the cited lines show it; the harness's write_notes requires a subject the knowledge store keeps (a few lower-case words, at most 80 characters and 6 digits, nothing its redaction would take); write_tenets refuses a summary naming a commit that is not the run's (a prefix of the run's commit is its own).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_write_tenets_refuses_a_summary_naming_a_commit_that_is_not_the_runs
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8a248978c, the carry's base.

## Break

write_tenets takes a summary naming a commit that is not the run's.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py b/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
@@ -95,7 +95,7 @@
     def write_tenets(arguments: Mapping[str, Any]) -> Built:
         tenets = tenets_record(dict(arguments))
         foreign = foreign_commits(str(tenets['summary']), context.commit)
-        if foreign:
+        if False:
             raise TenetsError(f'the summary names {", ".join(foreign)}, which reads as a commit, but this run\'s commit is '
                               f'{context.commit[:12]}: name that one, or no commit (write another id in other words)')
         key = (f'{artifact_prefix(context.run_id, context.agent_id, context.commit, context.attempt, "tenets")}'
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py:79: in test_3_write_tenets_refuses_a_summary_naming_a_commit_that_is_not_the_runs
E   assert (False, True,... False, False) == (True, True, ..., True, False)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_write_tenets_refuses_a_summary_naming_a_commit_that_is_not_the_runs
========================= 1 failed, 1 warning in 0.24s =========================
```

## Green

After `tenets_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** 3 write tenets refuses a summary naming a commit that is not the runs.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tenets_tools.py` write_tenets), the knowledge store's reader (`knowledge/notes.py`) and the shipped mapper skill, over the suite's run context; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, kept subjects and commits are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (write_tenets takes a summary naming a commit that is not the run's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/198 on voc-lead's carry of voc-mp-c's e5c7ee976 + 0e31dad55 as 7.279.00 (tree 402f5008, at 8a248978c), the first record of this test: the Break, Red and Green above are this run's.
