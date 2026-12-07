---
item: 7.419.01
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py::test_the_node_installer_keeps_the_shared_library_node_26_loads
digest: be82b3c1d314548bf42e0bc365ac256cfb963dd22c047fbe59785ee064eafcaf
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: c9289346d
tree: 167d148a743959e2ffe9a4daa35fe410c3005c12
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

install-node.sh purges libatomic1 again after the install, so the python and rust images lose the library Node 26's binary loads.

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
========================= 1 failed, 1 warning in 0.23s =========================
```

## Green

After `install-node.sh` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_images.py . [100%]
========================= 1 passed, 1 warning in 0.19s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The installer keeps the shared library Node 26 loads (libatomic1): installed by name before the purge and the autoremove, never purged, and `node --version` runs last.
- **Real path.** The real install-node.sh, read as it ships; nothing mocked.
- **Not a tautology.** The expected lines are the test's literals, not values computed from the script.
- **Fails on the break.** With the break (install-node.sh purges libatomic1 again after the install, so the python and rust images lose the library Node 26's binary loads), the test fails at its own assertion. Undoing the fix itself (curl installed alone) is red only as a ValueError from `lines.index`, before any assertion, so it is not this verdict's break: the presence asserts are voc-mp-e's train-20 follow-up.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 19 as 7.419.01 (at c9289346d, tree 167d148a), the first record of this test: the Break, Red and Green above are this run's.
