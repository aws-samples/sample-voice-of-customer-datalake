---
item: 7.598.00
test: voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_the_note_in_a_newer_releases_upgrade_notes_names_it
digest: 2bfd20101fe4cdfe8af4c4c3619fae844083aa1028a907ea6109f2c4105eb0e7
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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

With the bringing release found, no release is taken as newer, so a newer release's note never counts. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1320,7 +1320,7 @@
     parts = _RELEASE_HEADING.split(changelog)
     bodies = parts[2::2]   # newest first: each numbered section's body
     bringing = [index for index, body in enumerate(bodies) if 'LIFT_UPGRADE_NOTES' in body]
-    newer = bodies[:bringing[-1]] if bringing else []
+    newer = bodies[:bringing[-1]] if not bringing else []  # voc-eval2 break
     upgrades = [part.lower() for body in newer for part in _SECTION_HEADING.split(body)
                 if part.startswith('Upgrade notes')]
     return [name for name, phrases in notes
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py F           [100%]
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py:42: in test_the_note_in_a_newer_releases_upgrade_notes_names_it
E   AssertionError: assert ['question 13'] == []
E     
E     Left contains one more item: 'question 13'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_the_note_in_a_newer_releases_upgrade_notes_names_it
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py .           [100%]
========================= 1 passed, 1 warning in 0.42s =========================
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
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at a6d0f373d, tree a760b4aa), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
