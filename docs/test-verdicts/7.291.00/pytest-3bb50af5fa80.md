---
item: 7.291.00
test: voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_pin_is_one_exact_version_in_both_files
digest: 01b939fff1b6469cdc8466810a7bd7b1dd8590498bb0d444cf6296e1d1e41dd9
verdict: ACCEPT
evaluator: voc-eval/214
author: voc-mp-c/author
sha: b2146e06e
tree: ac537e10e538e37b326a8882b1ab6d0ed93c4ebb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Node.js 24 everywhere, pinned to one exact version, 24.22.3 (the owner: "move all to 24 and pin it"): the root `.nvmrc` and `.node-version` name it, every workflow's setup-node sets it up, the Node Lambdas run its major, the agent images install it, and every Node package's `engines` takes its major only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_pin_is_one_exact_version_in_both_files
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs`, `.github`, `tools` and root Node files were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b2146e06e, the carry's base.

## Break

`.node-version` names another Node than `.nvmrc` (24.22.2).

```diff
diff --git a/.node-version b/.node-version
--- a/.node-version
+++ b/.node-version
@@ -1 +1 @@
-24.22.3
+24.22.2
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py F          [100%]
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py:104: in test_the_pin_is_one_exact_version_in_both_files
E   AssertionError: assert (True, '24.22.2') == (True, '24.22.3')
E     
E     At index 1 diff: '24.22.2' != '24.22.3'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_pin_is_one_exact_version_in_both_files
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `.node-version` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py .          [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The pin is one exact version in both files.
- **Real path.** The repository's own files, read as the platform reads them: `.nvmrc`, `.node-version`, `.github/workflows/*.yml`, the CDK stacks under `lib/`, the agent images' Dockerfiles and the six packages' `package.json`; nothing mocked.
- **Not a tautology.** The expected versions are read from the pin (`.nvmrc`) and the test's literal floor, never from the file under check.
- **Fails on the break.** With the break (`.node-version` names another Node than `.nvmrc` (24.22.2)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/214 on voc-lead's carry of voc-mp-c's a38cfe24e as 7.291.00 (tree ac537e10, at b2146e06e), the first record of this test: the Break, Red and Green above are this run's.
