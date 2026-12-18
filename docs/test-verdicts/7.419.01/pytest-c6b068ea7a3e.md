---
item: 7.419.01
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py::test_the_node_installer_keeps_the_shared_library_node_26_loads
digest: 9ce7323f20cdbfbecc780ef0edfaee7b2e86d66ecc7a54c5a7a5071433767527
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 2038bc33e
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The python and rust agent images build again on Node 26.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py::test_the_node_installer_keeps_the_shared_library_node_26_loads
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 19's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at c9289346d.

## Break

Install-node.sh purges libatomic1 again after the install, so the python and rust images lose the library Node 26's binary loads.

```diff
diff --git a/voc-datalake/templates/orchestration/images/common/install-node.sh b/voc-datalake/templates/orchestration/images/common/install-node.sh
--- a/voc-datalake/templates/orchestration/images/common/install-node.sh
+++ b/voc-datalake/templates/orchestration/images/common/install-node.sh
@@ -27,6 +27,7 @@
   ln -sf "/opt/node/bin/${tool}" "/usr/local/bin/${tool}"
 done
 apt-get purge -y curl
+apt-get purge -y libatomic1
 apt-get autoremove -y
 rm -rf /var/lib/apt/lists/*
 # (no setuid or setgid file comes with it: install-base.sh's sweep holds for the whole image)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py:452: in test_the_node_installer_keeps_the_shared_library_node_26_loads
E   AssertionError: assert not ['apt-get purge -y libatomic1']
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py::test_the_node_installer_keeps_the_shared_library_node_26_loads
========================= 1 failed, 1 warning in 0.19s =========================
```

## Green

After `install-node.sh` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py . [100%]
========================= 1 passed, 1 warning in 0.14s =========================
```

## Reasons

- **Tests the item.** The installer keeps the shared library Node 26 loads (libatomic1): installed by name before the purge and the autoremove, never purged, and `node --version` runs last.
- **Real path.** The real install-node.sh, read as it ships; nothing mocked.
- **Not a tautology.** The expected lines are the test's literals, not values computed from the script.
- **Fails on the break.** With the break (install-node.sh purges libatomic1 again after the install, so the python and rust images lose the library Node 26's binary loads), the test fails at its own assertion. Undoing the fix itself (curl installed alone) is red only as a ValueError from `lines.index`, before any assertion, so it is not this verdict's break: the presence asserts are voc-mp-e's train-20 follow-up.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 19 as 7.419.01 (at c9289346d, tree 167d148a), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.419.01, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.419.01, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
