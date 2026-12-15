---
item: 7.598.00
test: voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's train 63 commit 2245904fa (tree d96f0bc4), the gate's own pinned command. The author's tree was not edited.

## Break

The command line's run --apply refusal no longer carries the RUNS_AFTER_M3_2 reason, so today's refusal is not seen. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -1165,1 +1165,1 @@
-    return m2.Reporter(RUN, True, now)(m1.REFUSED, reason=RUNS_AFTER_M3_2)
+    return m2.Reporter(RUN, True, now)(m1.REFUSED, reason=RUN_APPLY_NEEDS_HOLD)  # voc-eval2 break
```

## Red

```
______ test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes ______
<scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py:74: in test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes
    assert _run_apply_refused(script, monkeypatch, tmp_path) is True
E   AssertionError: assert False is True
E    +  where False = _run_apply_refused(<module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>, <_pytest.monkeypatch.MonkeyPatch object at 0xe0e46b53ce90>, PosixPath('<tmp>/test_a_lift_is_seen_today_refu0'))
FAILED <scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes
============================== 1 failed in 1.21s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_run_apply_lift_notes.py::test_a_lift_is_seen_today_refused_and_lifted_when_the_refusal_goes
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.56s ===============================
```

## Reasons

- **tests_item**: the test pins one of question 13's held note's rules, the one the break above breaks (the command line's run --apply refusal no longer carries the RUNS_AFTER_M3_2 reason, so today's refusal is not seen.).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert _run_apply_refused(script, monkeypatch, tmp_path) is True
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
