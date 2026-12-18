---
item: 7.279.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
digest: 78eb357fc39666902687b20f1779e6e6465152e1f9f82dfb8983fc92d987bf21
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at beef518c6, the carry's base.

## Break

A commit is foreign unless it is the run's whole commit (a prefix of it counts as foreign).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py b/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/tenets_tools.py
@@ -77,7 +77,7 @@
     """(the Mac's live run of 7.261.00: a tenets summary said "the checkout at 90da053", the run's commit being
     8d7711207860) Each commit-like token of ``summary`` that ``commit`` (the run's) does not start with."""
     own = commit.lower()
-    return [token for token in _COMMIT_LIKE.findall(summary) if not own.startswith(token.lower())]
+    return [token for token in _COMMIT_LIKE.findall(summary) if own != token.lower()]
 
 
 def handlers(context: Built, result: Callable[..., Built], record: Record) -> dict[str, Tool]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py:94: in test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
E   AssertionError: assert [['8d77112'],...0da053'], ...] == [[], [], [], ...0da053'], ...]
E     
E     At index 0 diff: ['8d77112'] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `tenets_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** 3 a commit is foreign unless the runs commit starts with it.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tenets_tools.py` write_tenets), the knowledge store's reader (`knowledge/notes.py`) and the shipped mapper skill, over the suite's run context; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, kept subjects and commits are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a commit is foreign unless it is the run's whole commit (a prefix of it counts as foreign)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/203 on voc-lead's carry of voc-mp-c's 7e749f7f9 as 7.283.00 (tree a3117441, at beef518c6): its file changed (test_1's rewrite beside it), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.279.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 61 (its landing fixes) (at 5115aaa68, tree 434fb577), for its own evaluator, voc-eval2: train 61 (its landing fixes) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 4eb4d7caf, tree a3f42673): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
