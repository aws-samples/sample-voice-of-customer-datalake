---
item: 7.279.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at beef518c6, the carry's base.

## Break

A subject keeps any number of digits.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -194,7 +194,7 @@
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
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py:69: in test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
E   AssertionError: assert ['build 12345...xxxxxxxxxxxx'] == ['build 12345...xxxxxxxxxxxx']
E     
E     At index 1 diff: 'build 1234567' != ''
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py::test_2_the_harness_keeps_six_digits_and_eighty_characters_and_refuses_seven_digits
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `role_tools.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_kb_findings.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** 2 the harness keeps six digits and eighty characters and refuses seven digits.
- **Real path.** The real harness tools (`runtime/harness/role_tools.py` write_notes, `tenets_tools.py` write_tenets), the knowledge store's reader (`knowledge/notes.py`) and the shipped mapper skill, over the suite's run context; nothing of the rule under test mocked.
- **Not a tautology.** The expected refusals, kept subjects and commits are the test's literals, not values the code under test computed.
- **Fails on the break.** With the break (a subject keeps any number of digits), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Re-recorded** by voc-eval/203 on voc-lead's carry of voc-mp-c's 7e749f7f9 as 7.283.00 (tree a3117441, at beef518c6): its file changed (test_1's rewrite beside it), which moved its digest. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.279.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval/248 on voc-lead's train 61 (its landing fixes) (at 5115aaa68, tree 434fb577), for its own evaluator, voc-eval2: train 61 (its landing fixes) edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's carry (at 4eb4d7caf, tree a3f42673): train 7.610.00's carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
