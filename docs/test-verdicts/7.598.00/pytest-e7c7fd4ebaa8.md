---
item: 7.598.00
test: voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_the_note_in_a_newer_releases_upgrade_notes_names_it
digest: 9fb4043a7721f2a68c5abef19c6795710e3dbd280f16b3680d1678a0b744be20
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: 2245904fa
tree: d96f0bc4e8a5d8a878c17bad9e3ba807f3cfbd9a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's follow-up 4 (12-14, "Yes, all four"): question 13's upgrade note, which the owner's acceptance (2026-12-10 23:23, "1. accept") placed in the release that lifts `run --apply`, is hel…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_the_note_in_a_newer_releases_upgrade_notes_names_it
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

With the bringing release found, no release is taken as newer, so a newer release's note never counts. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1156,1 +1156,1 @@
-    newer = bodies[:bringing[-1]] if bringing else []
+    newer = bodies[:bringing[-1]] if not bringing else []  # voc-eval2 break
```

## Red

```
___________ test_the_note_in_a_newer_releases_upgrade_notes_names_it ___________
<scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py:86: in test_the_note_in_a_newer_releases_upgrade_notes_names_it
    assert script.lift_notes_missing(_changelog(lifting, BRINGING)) == []
E   AssertionError: assert ['question 13'] == []
E     
E     Left contains one more item: 'question 13'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_the_note_in_a_newer_releases_upgrade_notes_names_it
============================== 1 failed in 0.59s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_the_note_in_a_newer_releases_upgrade_notes_names_it
============================== 1 passed in 1.11s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

```
============================== 1 passed in 0.55s ===============================
```

## Reasons

- **tests_item**: the test pins one of question 13's held note's rules, the one the break above breaks (with the bringing release found, no release is taken as newer, so a newer release's note never counts.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert script.lift_notes_missing(_changelog(lifting, BRINGING)) == []
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
