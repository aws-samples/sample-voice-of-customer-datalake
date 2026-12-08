---
item: 7.418.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_another_row_at_a_copys_key_stops_the_step_and_is_kept
digest: 9cb7e9f9f5797a515414d23a1f277f2c5768e184b305184d5efc0d366c81f2df
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The voc-projects wave: M2's company-personas step copies the deployment's company persona library into default, with each persona's avatar.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_another_row_at_a_copys_key_stops_the_step_and_is_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 18's frozen tip with its staged landing fixes (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at a2c912d05.

## Break

Another row at a copy's key stops the step under another reason than `family_differs`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1853,7 +1853,7 @@
 WOULD_COPY: Final = 'would_copy'
 COPIED: Final = 'copied'
 MORE_PAGES: Final = 'more_pages'
-FAMILY_DIFFERS: Final = 'family_differs'
+FAMILY_DIFFERS: Final = 'row_differs'
 #: M3's delta pass reached what M3-3b does not put again yet (the plugins' and design tools' settings): refused by
 #: name, never a walk reported done that did not walk.
 DELTA_NOT_BUILT: Final = 'delta_not_built'
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py F  [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py:188: in test_another_row_at_a_copys_key_stops_the_step_and_is_kept
E   AssertionError: assert ('refused', '...any_personas') == ('refused', '...any_personas')
E     
E     At index 1 diff: 'row_differs' != 'family_differs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py::test_another_row_at_a_copys_key_stops_the_step_and_is_kept
========================= 1 failed, 1 warning in 1.03s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 0.98s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_company_personas.py .  [100%]
========================= 1 passed, 1 warning in 0.97s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Another row at a copys key stops the step and is kept.
- **Real path.** The real operator step (`migrate_copy.py`'s company_personas step, `migration_library.py`, the row-object path) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (another row at a copy's key stops the step under another reason than `family_differs`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 18 as 7.418.00 (at a2c912d05, tree 2886c353), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.418.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
