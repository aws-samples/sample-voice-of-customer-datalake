---
item: 7.211.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_the_approver_sees_both_claims_with_their_citations
digest: 48e50b3cdc421ad2fe93664139d175f13cc23c5a1447e545d044a2b988feea76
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

A refresh never silently replaces a cited claim it contradicts (the owner's 08:40, KB P2). In a document the refresh learns again, a previous machine claim it does not say again, on a subject it says something new on, stays when it is cited and its citations are not known gone; the refreshed claims on that subject are flagged against it (with the version they start from), not applied, and the approver sees both claims with their citations. A subject a person's edit holds is never contested this way; an edit that says or replaces the refreshed claim settles the flag; the agents' read leaves the flag out.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_the_approver_sees_both_claims_with_their_citations
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at f4f68aac1, the carry's base.

## Break

The review never renders the "contradicts version N's claim" section.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -330,7 +330,7 @@
     if against_edits:
         lines += ['', '## Flagged for review: contradicts an edit, not applied', '']
         lines += _claims([f.claim for f in against_edits], numbers)
-    for since in sorted({f.since for f in contradicted if not f.edit.author}):
+    for since in ():
         version = f"version {since}'s claim" if since else "the previous version's claim"
         lines += ['', f'## Flagged for review: contradicts {version}, which is kept; not applied', '']
         lines += _contradictions([f for f in contradicted if not f.edit.author and f.since == since], numbers)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py:43: in test_the_approver_sees_both_claims_with_their_citations
E   AssertionError: assert 1 == 2
E    +  where 1 = len(['# Conventions: `packages/web`\n\n- **input validation**: Only divide() validates its input.[^1]\n\n[^1]: `packages/web/src/app.ts:12`\n'])
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py::test_the_approver_sees_both_claims_with_their_citations
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_contradiction.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The review shows the flagged claim, the claim it contradicts, and both claims' citations.
- **Real path.** The real `reduce_package`, `apply_edits`, `render` and the pack's JSON, on fixed notes: the module's own edges.
- **Not a tautology.** The expected claims, flags and texts are literals of the test, not values the code under test computed.
- **Fails on the break.** With the section gone, the text has no flagged section to split on.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/112 on the carry of 7.176.00 as 7.211.00 (tree 696eed69, at 01dde8fe1), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/116 on the carry of voc-mp-b's 4b2f8e1ae as 7.213.02 (tree b9be0b35, at f4f68aac1): three tests added to this file moved its digest, this test's body unchanged; the Break, Red and Green above are this run's.
