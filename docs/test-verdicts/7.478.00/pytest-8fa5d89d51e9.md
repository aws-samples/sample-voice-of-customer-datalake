---
item: 7.478.00
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_dry_run_counts_what_the_apply_would_delete_and_writes_nothing
digest: 543f499201a3bc7327ffaea5c9f44e5d26c793310624a3005ede61caa811a241
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4, option C part 2 (the owner's 12-08 decision; voc-lead's 18:46 (b)): `expire_processed.py
expire-processed [--apply]` deletes each of default's processed copies on its source's own date (90 days, at the next
day's midnight UTC). Opening checks by name before any write; each copy judged by a HEAD (due, waiting, unstamped,
malformed); a due copy deleted as the bucket's rule deletes (a delete marker, only while the version read is current,
an upload landed in between never hidden), under one hold of the migration lock per page with a due copy; each delete's
contentless record pending before and deleted or changed after; a refusal or an AWS fault stops by name with its
counts; a completed apply settles the records a stop left pending as `not_current`; an applied run recorded with its
operator.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_dry_run_counts_what_the_apply_would_delete_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's staged train 31 tree (25b4f4f77: 698db5706 with its landing fixes), nothing else unstaged. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

A dry run counts the deletes it made (none), not the due copies. In the scratch tree:

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -204,7 +204,7 @@
         """The report's counts: ``expired`` (applied, with ``due`` and ``changed``) or ``would_expire`` (a dry run),
         ``waiting``, ``unstamped``, ``malformed``, the earliest waiting date; never a key."""
         done = ({EXPIRED: self.deleted, expiry.DUE: self.verdicts[expiry.DUE], expiry.CHANGED: self.changed}
-                if apply else {WOULD_EXPIRE: self.verdicts[expiry.DUE]})
+                if apply else {WOULD_EXPIRE: self.deleted})
         kept = {verdict: self.verdicts[verdict] for verdict in (expiry.WAITING, expiry.UNSTAMPED, expiry.MALFORMED)}
         return {'processed': {**done, **kept, **({'next_due': self.next_due} if self.next_due else {})}}
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py F               [100%]
voc-datalake/lambda/shared/test/test_expire_processed.py:156: in test_a_dry_run_counts_what_the_apply_would_delete_and_writes_nothing
E   AssertionError: assert {'would_expir...rmed': 1, ...} == {'would_expir...rmed': 1, ...}
E     
E     Omitting 4 identical items, use -vv to show
E     Differing items:
E     {'would_expire': 0} != {'would_expire': 2}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_dry_run_counts_what_the_apply_would_delete_and_writes_nothing
========================= 1 failed, 1 warning in 0.73s =========================
```

## Green

After `expire_processed.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.68s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: a dry run of two pages counts 2 `would_expire` and the rest by verdict, and writes nothing.
- **real_path**: option C part 2's own command (`scripts/workspaces/expire_processed.py` `expire_processed_step`) on its injected store of fakes, as the runner calls it.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, ids, keys and records are the test's literals, rows it wrote to moto or digests of rows read back from moto, not values the code under test computed for itself.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto, in process).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval2: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
