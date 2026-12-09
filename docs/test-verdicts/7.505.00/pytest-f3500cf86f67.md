---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_store_with_no_close_writer_refuses_named
digest: e714d77a6484eca8ab9ee03eb6b1b7a303c2f60da929afaaeb6a13621c137a71
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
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

3h-M3, the cut-over, slice M3-5: the opening's close, step 7's last part (an operator's script; nothing changes for anyone: run reaches it only through an opening, which needs M3-4's routes, M3-3b's…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_store_with_no_close_writer_refuses_named
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

Store's unwired write_close refuses lock_lost instead of close_not_wired

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_cutover.py b/voc-datalake/scripts/workspaces/migrate_cutover.py
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -215,7 +215,7 @@
     #: Write the opening's close (scripts/workspaces/migrate_close.py's one transaction): ``(default, listing key,
     #: freeze_holder, holder)``, None when written, else the refusal. Unwired refuses, named.
     write_close: Callable[[str, Mapping[str, str], str, str], str | None] = (
-        lambda _default, _listing, _freeze, _holder: CLOSE_NOT_WIRED)
+        lambda _default, _listing, _freeze, _holder: closer.LOCK_LOST)  # voc-eval break
     #: A workspace's name from its ``META`` (strongly consistent, the name only), or None: default's listing row's key
     #: (``meta``'s read projects the status and creator only). Unwired reads None: the close refuses, named.
     listing_name: Callable[[str], str | None] = lambda _ws: None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py F          [100%]
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py:142: in test_a_store_with_no_close_writer_refuses_named
E   AssertionError: assert ('lock_lost', 'marked') == ('close_not_wired', 'marked')
E     
E     At index 0 diff: 'lock_lost' != 'close_not_wired'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_cutover_close.py::test_a_store_with_no_close_writer_refuses_named
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `migrate_cutover.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_cutover_close.py .          [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A store with no close writer refuses named.
- **Real path.** The real close and cut-over (scripts/workspaces/migrate_close.py, migrate_cutover.py, migrate_mark.py) against moto's tables or a recording store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (store's unwired write_close refuses lock_lost instead of close_not_wired), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.505.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
