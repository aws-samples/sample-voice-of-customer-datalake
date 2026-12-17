---
item: 7.476.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_store_with_no_mark_writer_refuses_named
digest: 0069ccfd66ee03b2493721c5e87995e0a94ca5e0ee5a8f475e09263d2505fe3a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the cut-over, M3-4 part 2: the mark's writer (docs/multi-workspace.md, "The cut-over mark", step 4).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_store_with_no_mark_writer_refuses_named
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/scripts/workspaces/migrate_cutover.py`, `write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: MARK_NOT_WIRED` became `write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: None  # voc-eval3 break`. In my scratch tree at train 31's frozen sha (698db5706) with the landing fixes staged (tree 25b4f4f7, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -255,7 +255,7 @@
     release: Callable[[], str] = lambda: ''
     #: Write the mark (scripts/workspaces/migrate_mark.py's one transaction): ``(row, freeze_holder)``, None when
     #: written, else the refusal. Unwired (a store that cannot write it) refuses, named.
-    write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: MARK_NOT_WIRED
+    write_mark: Callable[[Mapping[str, Any], str], str | None] = lambda _row, _freeze: None  # voc-eval3 break
     #: Write the opening's close (scripts/workspaces/migrate_close.py's one transaction): ``(default, listing key,
     #: freeze_holder, holder)``, None when written, else the refusal. Unwired refuses, named.
     write_close: Callable[[str, Mapping[str, str], str, str], str | None] = (
```

## Red

```
________________ test_a_store_with_no_mark_writer_refuses_named ________________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py:270: in test_a_store_with_no_mark_writer_refuses_named
    assert _run(script, fake, verify=_verified(VERIFIED), opening=_opening(fake)).get('reason') == 'mark_not_wired'
E   AssertionError: assert None == 'mark_not_wired'
E    +  where None = <built-in method get of dict object at 0xea39f0d14dc0>('reason')
E    +    where <built-in method get of dict object at 0xea39f0d14dc0> = {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
E    +      where {'status': 'ready', 'step': 'run', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...} = _run(<module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>, <shared.test.test_migrate_cutover_script.FakeStore object at 0xea39f0e91940>, verify=<function _verified.<locals>.<lambda> at 0xea39f305acf0>, opening=<function _opening.<locals>.run at 0xea39f305ae50>)
E    +        where <function _verified.<locals>.<lambda> at 0xea39f305acf0> = _verified({'status': 'ready', 'summary': {'families': 3, 'digest': 'aaaaaaaaaaaaaaaa'}})
E    +        and   <function _opening.<locals>.run at 0xea39f305ae50> = _opening(<shared.test.test_migrate_cutover_script.FakeStore object at 0xea39f0e91940>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_store_with_no_mark_writer_refuses_named
============================== 1 failed in 1.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_cutover_mark.py::test_a_store_with_no_mark_writer_refuses_named
============================== 1 passed in 1.66s ===============================
```

```
============================== 1 passed in 1.63s ===============================
```

```
============================== 1 passed in 1.68s ===============================
```

## Reasons

`test_a_store_with_no_mark_writer_refuses_named`: as its name says. Real path: M3's own run (scripts/workspaces/migrate_cutover.py ``run_step``, ``mark_held``, ``lifted``) over the test's recording store and its stand-in verify and opening (seams the run takes); the rule under test is the script's own code, none of it mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
- **Re-recorded** by voc-eval3/1: train 34's frozen sha (740b2ee67, nothing staged): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its Break's own changed lines refitted where only their context moved, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 51 (at 724b6aa1f) as 7.476.00, for its own evaluator, voc-eval3: 7.567.00 (9b39c653f, 724b6aa1f) edited this test's file or a test module it imports (test_migrate_cutover_mark.py), which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a3f42673 at 4eb4d7caf18563639092f51a545aad77e6f5cd79 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 22:48 split of 7.610.00's records.
