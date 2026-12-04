---
item: 7.279.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 8a248978c, the carry's base.

## Break

A subject keeps any number of digits.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -179,7 +179,7 @@
     notes.py, test_engineering_kb_findings.py holds that none the store drops is kept)."""
     flat = ' '.join(value.casefold().split()) if isinstance(value, str) else ''
     # (not cut to 80 as the store cuts: NOTE_SUBJECT refuses a longer one, and a cut could end on a space the store strips)
-    if _REDACTABLE.search(flat) or sum(ch.isdigit() for ch in flat) > MAX_SUBJECT_DIGITS or redact(flat) != flat:
+    if _REDACTABLE.search(flat) or redact(flat) != flat:
         return ''
     return flat if NOTE_SUBJECT.fullmatch(flat) else ''
 
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py:63: in test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
E   AssertionError: assert ['build 12345...xxxxxxxxxxxx'] == ['build 12345...xxxxxxxxxxxx']
E     
E     At index 1 diff: 'build 1234567' != ''
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
========================= 1 failed, 1 warning in 0.24s =========================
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
========================= 1 passed, 1 warning in 0.20s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.20s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** 2 the harness keeps six digits and eighty characters and refuses seven digits.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tenets_tools.py` write_tenets), the knowledge store's reader (`knowledge/notes.py`) and the shipped mapper skill, over the suite's run context; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, kept subjects and commits are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a subject keeps any number of digits), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/198 on voc-lead's carry of voc-mp-c's e5c7ee976 + 0e31dad55 as 7.279.00 (tree 402f5008, at 8a248978c), the first record of this test: the Break, Red and Green above are this run's.
