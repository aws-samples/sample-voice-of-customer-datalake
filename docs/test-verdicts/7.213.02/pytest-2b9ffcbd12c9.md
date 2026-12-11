---
item: 7.213.02
test: voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py::test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
digest: 5c32e3ffcc0cc3670b3476d818b5868f32257ee65b22ecb020a3143408b2bf20
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Tests only: three tests pin knowledge-pack behaviour found unpinned in evaluation: a claim said again on a subject a person's edit holds is flagged against the edit, not applied beside it, while another subject is contested (the reduce's held-subjects condition); a rejection's reason has its runs of spaces and line breaks folded to one space, and is kept folded; the reject answer and every read name who rejected a version.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py::test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

A rejection's reason is only trimmed: its runs of spaces and line breaks are kept.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/store.py b/voc-datalake/lambda/engineering/knowledge/store.py
--- a/voc-datalake/lambda/engineering/knowledge/store.py
+++ b/voc-datalake/lambda/engineering/knowledge/store.py
@@ -332,7 +332,7 @@
         transaction; it can no longer be approved, and the agents never read it (they read the approved version)."""
         if not (by.kind == 'person' and by.admin):
             raise PackForbidden('only an administrator rejects a knowledge pack')
-        text = ' '.join(str(reason or '').split())
+        text = str(reason or '').strip()
         if not text or len(text) > MAX_REJECT_REASON:
             raise PackError(f'a rejection has a reason of 1-{MAX_REJECT_REASON} characters')
         current = self.version(ws, connection, package, version)
```

## Red

```
_______ test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded ________
<scratch>/voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py:68: in test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
    assert answer['version']['rejected_reason'] == REASON
E   AssertionError: assert 'The conventi... indent rule.' == 'The conventi... indent rule.'
E     
E     - The conventions document misreads the indent rule.
E     + The conventions   document
E     +  misreads	the indent rule.
FAILED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py::test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
============================== 1 failed in 1.23s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py::test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
============================== 1 passed in 1.12s ===============================
```

```
============================== 1 passed in 0.91s ===============================
```

```
============================== 1 passed in 1.10s ===============================
```

## Reasons

- **Tests the item.** Through the API, a reason with runs of spaces, a tab and a line break is answered and read back folded to one line.
- **Real path.** The real Agents API handler, the route through `PackStore`, over the suite's moto table and its signed-in callers: the API edge.
- **Not a tautology.** The expected reason is the test file's literal, not one the code under test computed.
- **Fails on the break.** With the break (a rejection's reason is only trimmed: its runs of spaces and line breaks are kept.), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.213.02, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
