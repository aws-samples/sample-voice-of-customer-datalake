---
item: 7.231.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_a_differing_flag_kept_with_its_document_still_reads_as_differing
digest: 5ba0d0ed887567a7a508b60e0ec17c52fa503cea3c0dc9130ce8fbb768c5dcf1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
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

A refreshed claim that differs from a kept claim on its subject, with no cue that it opposes it, is flagged as differing, not as contradicting (the Mac's b- check of 7.223.00): an opposed pair still reads "contradicts"; neither is applied; `pack.json` writes `opposed` only when false, and an older flag and a person's edit's flag read as opposed; with 7.226.00's two open pins (a note's refused count outside its equality, and the stored count read back up to 1000).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_a_differing_flag_kept_with_its_document_still_reads_as_differing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6e1a0216b, the carry's base.

## Break

A document kept from the previous version loses its flags.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -368,7 +368,6 @@
     for kind in KINDS:
         if previous is not None and kind not in learned:
             documents[kind] = tuple(previous.documents.get(kind, ()))
-            flagged.extend(f for f in previous.flagged if f.claim.kind == kind)
             reworded.extend(f for f in previous.reworded if f.claim.kind == kind)
             if base is not None and documents[kind]:
                 kept[kind] = previous.kept.get(kind, base)
```

## Red

```
____ test_a_differing_flag_kept_with_its_document_still_reads_as_differing _____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py:99: in test_a_differing_flag_kept_with_its_document_still_reads_as_differing
    assert DIFFERS in render(later, 'architecture')
E   assert "## Flagged for review: differs from version 3's claim on this subject: check whether it adds to it or replaces it; no...roving applies the rest of this draft and keeps version 3's claim as it is; rejecting applies nothing from this draft)" in '# Architecture: `tests`\n\n_Kept from version 4 (built from commit `a1a1a1a1a1a1`): this refresh learned nothing new ... one flat file, tests/test\\_ops.py, named after the operations module it covers.[^1]\n\n[^1]: `tests/test_ops.py:3`\n'
E    +  where '# Architecture: `tests`\n\n_Kept from version 4 (built from commit `a1a1a1a1a1a1`): this refresh learned nothing new ... one flat file, tests/test\\_ops.py, named after the operations module it covers.[^1]\n\n[^1]: `tests/test_ops.py:3`\n' = render(Pack(package='tests', documents={'architecture': (Note(kind='architecture', package='tests', claim='All tests live in ...version=4, built_from='a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1')}, dropped=(), dropped_since=0, stale=(), reworded=()), 'architecture')
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_a_differing_flag_kept_with_its_document_still_reads_as_differing
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_flag_differs.py::test_a_differing_flag_kept_with_its_document_still_reads_as_differing
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.53s ===============================
```

## Reasons

- **Tests the item.** A differing flag kept with its document still reads as differing.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json` and `from_json` over real `Note`s, with the fixture's citation rules; nothing of the reduce mocked.
- **Not a tautology.** The expected headings, claims and flags are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (a document kept from the previous version loses its flags), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/139 on voc-lead's carry of voc-mp-b's 063c331a9 as 7.231.00 (tree 838dd3a1, at 6e1a0216b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/196 on voc-lead's carry of voc-mp-b's beedc08dc as 7.277.00 (tree dc2b962b, at b36240827): its file changed (the differs heading's literal follows the reducer's new wording), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.231.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
