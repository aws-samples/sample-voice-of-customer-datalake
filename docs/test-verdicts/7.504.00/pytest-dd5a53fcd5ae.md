---
item: 7.504.00
test: voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_every_page_is_guarded_before_it_is_read_and_its_writes_made_before_the_next
digest: 4f8501b9a947edf2bf1eec36876e4c007690cf9ee1ddebd1a3109d0f7676c618
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 033a5de5f
tree: ea9696eec862c28f09e85e0bed3b5c5a13d20a26
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-5a: the open-writes steps' engine, with no caller yet (voc-mp-e's 11:0x split; M3-5 wires it into the cut-over's run).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_every_page_is_guarded_before_it_is_read_and_its_writes_made_before_the_next
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

the steps' walks call the guard only before their first page

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_open_writes.py b/voc-datalake/scripts/workspaces/migrate_open_writes.py
--- a/voc-datalake/scripts/workspaces/migrate_open_writes.py
+++ b/voc-datalake/scripts/workspaces/migrate_open_writes.py
@@ -119,7 +119,8 @@
     writes a page before the next is read. At most ``max_pages`` (more: RouteStopped ``page_cap_reached``)."""
     cursor: routes.Cursor = None
     for _ in range(max_pages):
-        guard()
+        if cursor is None:  # voc-eval break
+            guard()  # voc-eval break
         rows, cursor = page(cursor)
         yield rows
         if not cursor:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py F            [100%]
voc-datalake/lambda/shared/test/test_migrate_open_writes.py:183: in test_every_page_is_guarded_before_it_is_read_and_its_writes_made_before_the_next
E   assert 4 == (((5 + 3) + 1) + 2)
E    +  where 4 = len([False, True, True, True])
FAILED voc-datalake/lambda/shared/test/test_migrate_open_writes.py::test_every_page_is_guarded_before_it_is_read_and_its_writes_made_before_the_next
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `migrate_open_writes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_open_writes.py .            [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every page is guarded before it is read and its writes made before the next.
- **Real path.** The real open-writes engine (scripts/workspaces/migrate_open_writes.py) against moto's tables; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the steps' walks call the guard only before their first page), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.504.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
