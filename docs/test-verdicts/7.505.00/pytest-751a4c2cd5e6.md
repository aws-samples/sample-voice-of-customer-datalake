---
item: 7.505.00
test: voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
digest: a112cc12d3a4ab4f9fc747fc38e956b144405391855094a1d69683706f4e2435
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 35's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 033a5de5f.

## Break

the live-hold check's stale bound becomes '' (any renewal is live)

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_close.py b/voc-datalake/scripts/workspaces/migrate_close.py
--- a/voc-datalake/scripts/workspaces/migrate_close.py
+++ b/voc-datalake/scripts/workspaces/migrate_close.py
@@ -94,4 +94,5 @@
 def write_close(transact: Callable[..., Any], items: list[dict[str, Any]], holder: str) -> str | None:
     """Send the close's transaction, its token ``close_token(holder)`` (the mark's sender, ``mark_writer.send``):
     None when written, else the refusal (``REASONS``, ``CLOSE_CANCELLED``); any other error raises."""
+    if items: items[1]['ConditionCheck']['ExpressionAttributeValues'][':stale'] = ''  # voc-eval break
     return mark_writer.send(transact, items, close_token(holder), REASONS, CLOSE_CANCELLED)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py F           [100%]
voc-datalake/lambda/shared/test/test_migrate_close_writer.py:96: in test_a_lock_that_is_not_this_runs_live_hold_is_refused
E   AssertionError: assert None == 'lock_lost'
E    +  where None = _close(<module 'migrate_cutover' from '<scratch>/voc-datalake/scripts/workspaces/migrate_cutover.py'>, {'workspaces': dynamodb.Table(name='voc-workspaces'), 'aggregates': dynamodb.Table(name='voc-aggregates'), 'default': 'ws_01M9DASG6P1MKB3K1MXV1BBGXN'}, now=(datetime.datetime(2026, 12, 8, 12, 0, tzinfo=datetime.timezone.utc) + datetime.timedelta(seconds
E    +    where datetime.timedelta(seconds=7200) = timedelta(hours=2)
FAILED voc-datalake/lambda/shared/test/test_migrate_close_writer.py::test_a_lock_that_is_not_this_runs_live_hold_is_refused
========================= 1 failed, 1 warning in 0.85s =========================
```

## Green

After `migrate_close.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_close_writer.py .           [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A lock that is not this runs live hold is refused.
- **Real path.** The real close and cut-over (scripts/workspaces/migrate_close.py, migrate_cutover.py, migrate_mark.py) against moto's tables or a recording store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the live-hold check's stale bound becomes '' (any renewal is live)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 35 as 7.505.00 (at 033a5de5f, tree ea9696ee), the first record of this test. The Break, Red and Green above are this run's.
