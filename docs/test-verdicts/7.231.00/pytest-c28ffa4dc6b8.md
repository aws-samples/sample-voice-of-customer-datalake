---
item: 7.231.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py::test_two_notes_alike_but_for_their_refused_count_are_one_note
digest: 05b27af6dd00d164dc8d0c165db113590e5c8b6590b6c9a00a73b4ac4a6af9d6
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py::test_two_notes_alike_but_for_their_refused_count_are_one_note
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 6e1a0216b, the carry's base.

## Break

The refused count is part of what a note is (equality and matching see it).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/notes.py b/voc-datalake/lambda/engineering/knowledge/notes.py
--- a/voc-datalake/lambda/engineering/knowledge/notes.py
+++ b/voc-datalake/lambda/engineering/knowledge/notes.py
@@ -107,7 +107,7 @@
     #: (the Mac's b- check of 7.223.00) How many of the citations its mapper gave were refused (``parse_notes``): the
     #: approver is told the claim stands on fewer than it was written with. Not part of what the claim is: two notes
     #: alike but for it are the same note.
-    refused: int = field(default=0, compare=False)
+    refused: int = 0
 
     @property
     def key(self) -> str:
```

## Red

```
________ test_two_notes_alike_but_for_their_refused_count_are_one_note _________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py:20: in test_two_notes_alike_but_for_their_refused_count_are_one_note
    assert _counted(1) == _counted(0)
E   AssertionError: assert Note(kind='co...'', refused=1) == Note(kind='co...'', refused=0)
E     
E     Omitting 6 identical items, use -vv to show
E     Differing attributes:
E     ['refused']
E     
E     Drill down into differing attribute refused:
E       refused: 1 != 0
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py::test_two_notes_alike_but_for_their_refused_count_are_one_note
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_refused_pins.py::test_two_notes_alike_but_for_their_refused_count_are_one_note
============================== 1 passed in 0.53s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.77s ===============================
```

## Reasons

- **Tests the item.** Two notes alike but for their refused count are one note.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json` and `from_json` over real `Note`s, with the fixture's citation rules; nothing of the reduce mocked.
- **Not a tautology.** The expected headings, claims and flags are the test's literals over its own notes, not values computed.
- **Fails on the break.** With the break (the refused count is part of what a note is (equality and matching see it)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/139 on voc-lead's carry of voc-mp-b's 063c331a9 as 7.231.00 (tree 838dd3a1, at 6e1a0216b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.231.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
