---
item: 7.527.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_the_default_slugs_guard_is_released_by_a_discard_alone[discard]
digest: 0a5ac6e551bdbb675f72a54690b15caccb4813f07f23e5041d58ff15db5f1f88
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: the discard's follow-up, the owner's decisions of 2026-12-09 (1 to 3) and its carry's nits.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_the_default_slugs_guard_is_released_by_a_discard_alone[discard]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

A discard marks default's slug deleted instead of releasing it.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -1723,7 +1723,7 @@
     """The slug guard, last: a discard of the migration's ``default`` releases it, so a later M2 can make a new
     ``default`` (the owner's decision, 2026-12-09); every other delete marks it and keeps it, never reused."""
     slug = str(ctx.job.get('slug') or '')
-    if is_discard(ctx.job) and slug == DEFAULT_WORKSPACE_SLUG:
+    if False:  # voc-eval3 break
         ctx.control.release_slug(slug)
     else:
         ctx.control.mark_slug_deleted(slug, ctx.now().isoformat())
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py F         [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:197: in test_the_default_slugs_guard_is_released_by_a_discard_alone
E   AssertionError: assert {'pk': 'SLUG#default', 'sk': 'META', 'workspace_id': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'created_at': '2026-11-01T00:00:00+00:00', ...} is None
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_the_default_slugs_guard_is_released_by_a_discard_alone[discard]
========================= 1 failed, 1 warning in 3.79s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 3.60s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 3.54s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 3.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The default slugs guard is released by a discard alone.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a discard marks default's slug deleted instead of releasing it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
