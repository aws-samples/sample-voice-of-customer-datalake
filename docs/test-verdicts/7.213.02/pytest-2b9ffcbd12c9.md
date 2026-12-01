---
item: 7.213.02
test: voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py::test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
digest: 22e79e42bd8dc83feba3e6efb7ba2137f9563a6f5c7408dd0ab7b1aa168c3825
verdict: ACCEPT
evaluator: voc-eval/116
author: voc-mp-b/author
sha: f4f68aac1
tree: b9be0b355052d2658cb309eafe1f8b829ea633bd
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
@@ -308,7 +308,7 @@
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
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py F [100%]
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py:68: in test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
E   AssertionError: assert 'The conventi... indent rule.' == 'The conventi... indent rule.'
E     
E     - The conventions document misreads the indent rule.
E     + The conventions   document
E     +  misreads	the indent rule.
FAILED voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py::test_a_reasons_runs_of_spaces_are_folded_to_one_and_kept_folded
========================= 1 failed, 1 warning in 0.90s =========================
```

## Green

After `store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py . [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py . [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_knowledge_reject.py . [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Through the API, a reason with runs of spaces, a tab and a line break is answered and read back folded to one line.
- **Real path.** The real Agents API handler, the route through `PackStore`, over the suite's moto table and its signed-in callers: the API edge.
- **Not a tautology.** The expected reason is the test file's literal, not one the code under test computed.
- **Fails on the break.** With the break (a rejection's reason is only trimmed: its runs of spaces and line breaks are kept.), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1), the first record of this test: the Break, Red and Green above are this run's.
