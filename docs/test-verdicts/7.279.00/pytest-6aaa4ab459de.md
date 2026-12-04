---
item: 7.279.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_write_notes_refuses_a_note_without_a_subject_and_writes_one_with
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_write_notes_refuses_a_note_without_a_subject_and_writes_one_with
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8a248978c, the carry's base.

## Break

write_notes takes a note without a subject.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -196,8 +196,6 @@
         raise ValueError(f'a note\'s kind is one of {", ".join(NOTE_KINDS)}')
     # The subject notes.py keeps when it reads the note back (subject_of): one it would drop is no subject.
     subject = kept_subject(item.get('subject'))
-    if not subject:
-        raise ValueError(NO_SUBJECT)
     citations = item.get('citations')
     if (not isinstance(citations, list) or not 0 < len(citations) <= MAX_CITATIONS
             or not all(isinstance(c, str) and 0 < len(c) <= 600 for c in citations)):
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py:46: in test_2_write_notes_refuses_a_note_without_a_subject_and_writes_one_with
E   AssertionError: assert (False, False...or handling']) == (True, True, ...or handling'])
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_write_notes_refuses_a_note_without_a_subject_and_writes_one_with
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `role_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** 2 write notes refuses a note without a subject and writes one with.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tenets_tools.py` write_tenets), the knowledge store's reader (`knowledge/notes.py`) and the shipped mapper skill, over the suite's run context; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, kept subjects and commits are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (write_notes takes a note without a subject), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/198 on voc-lead's carry of voc-mp-c's e5c7ee976 + 0e31dad55 as 7.279.00 (tree 402f5008, at 8a248978c), the first record of this test: the Break, Red and Green above are this run's.
