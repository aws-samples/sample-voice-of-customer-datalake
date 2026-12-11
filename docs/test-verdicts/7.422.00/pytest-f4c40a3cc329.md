---
item: 7.422.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_moved_prototype_version_names_the_pin_form_its_copy_keeps
digest: b6dc60059d8292c1d38f300bd38a3850736122e28715fed78298cc78433dcb26
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2, the voc-projects wave: a prototype version moved into default names the pin form its copy keeps.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_moved_prototype_version_names_the_pin_form_its_copy_keeps
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 21's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b57e61415.

## Break

M2's copy of a prototype version names no pin form (the stamp left out).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_row_objects.py b/voc-datalake/scripts/workspaces/migration_row_objects.py
--- a/voc-datalake/scripts/workspaces/migration_row_objects.py
+++ b/voc-datalake/scripts/workspaces/migration_row_objects.py
@@ -272,7 +272,7 @@
         # version without one is refused its testers' card (project_validation_routes.py ``save_validation_form``).
         # The forms step copies the form under the formula's id: the copy names it. ``form_id_of`` gives a version
         # already naming a valid form that form, unchanged, and every other one the formula's.
-        changed[PIN_FORM_FIELD] = form_id_of(item)
+        pass  # voc-eval break
     if has_page(item, source_pk) and item.get(PROTOTYPE_URL) and item.get(PROTOTYPE_FORMAT) != HTML_FORMAT:
         # The generator reads a revision's base from its page on the format or the URL (document_generator/handler.py
         # ``_prior_prototype_html``), else from ``content``: the URL dropped, the format keeps that decision (the
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py F   [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py:316: in test_a_moved_prototype_version_names_the_pin_form_its_copy_keeps
E   AssertionError: assert None == 'pf_db4b303ef3776e1a'
E    +  where None = <built-in method get of dict object at 0xf89f86b7b5c0>('pin_form_id')
E    +    where <built-in method get of dict object at 0xf89f86b7b5c0> = {'pk': 'WS#ws_01M9JFJY78ZZBGVRJ6CJVH4RZA#PROJECT#proj_1', 'sk': 'PROTOTYPE#doc_2', 'document_id': 'doc_2', 'document_type': 'prototype', ...}.get
E    +    and   'pin_form_id' = prototype_pins.PIN_FORM_FIELD
E    +  and   'pf_db4b303ef3776e1a' = <function pin_form_id at 0xf89f8b10fa00>('doc_2')
E    +    where <function pin_form_id at 0xf89f8b10fa00> = prototype_pins.pin_form_id
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py::test_a_moved_prototype_version_names_the_pin_form_its_copy_keeps
========================= 1 failed, 1 warning in 1.06s =========================
```

## Green

After `migration_row_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_project_objects.py .   [100%]
========================= 1 passed, 1 warning in 1.04s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A moved prototype version names the pin form its copy keeps: the formula's id where none or an invalid one is stored, a valid stored id kept, none for a row without a document id or an older DOC# row, and the source row unchanged.
- **Real path.** The real operator step (`migrate_copy.py`'s projects step, `migration_row_objects.py`'s rewrite, `shared/prototype_pins.py`) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected ids are the test's literals or `pin_form_id` of the test's own document ids.
- **Fails on the break.** With the break (m2's copy of a prototype version names no pin form (the stamp left out)), the test fails at its own assertion; it is red at its own assertion on an older `DOC#` row of the prototype type is stamped too, not only a `PROTOTYPE#` version too.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 21 as 7.422.00 (at b57e61415, tree d32dd7fc), the first record of this test (pre-judged GO at voc-mp-g's b174225c0, 15:53). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.422.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.422.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 38 (at ecf475a6b) as 7.422.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.422.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.422.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
