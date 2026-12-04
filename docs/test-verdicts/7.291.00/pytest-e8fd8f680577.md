---
item: 7.291.00
test: voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_agent_images_install_the_pin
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_agent_images_install_the_pin
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs`, `.github`, `tools` and root Node files were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at b2146e06e, the carry's base.

## Break

The python agent image installs another Node (24.22.2).

```diff
diff --git a/voc-datalake/templates/orchestration/images/python/Dockerfile b/voc-datalake/templates/orchestration/images/python/Dockerfile
--- a/voc-datalake/templates/orchestration/images/python/Dockerfile
+++ b/voc-datalake/templates/orchestration/images/python/Dockerfile
@@ -16,7 +16,7 @@
 # Node.js from its official release tarball, checked against the release's SHASUMS256.txt, root-owned under /opt/node
 # (on PATH through /usr/local/bin, which `code` cannot write).
 COPY templates/orchestration/images/common/install-node.sh /tmp/install-node.sh
-RUN sh /tmp/install-node.sh 24.22.3 261af2af250dfd7e9f25cf151d1b2713a0adf8f10a9ad116c4947f68627affe8 \
+RUN sh /tmp/install-node.sh 24.22.2 261af2af250dfd7e9f25cf151d1b2713a0adf8f10a9ad116c4947f68627affe8 \
  && rm /tmp/install-node.sh
 
 # Kiro CLI (7.53.00, the Kiro harness: -c engineeringHarness), pinned, its archive checked against the sha256 Kiro
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py F          [100%]
voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py:121: in test_the_agent_images_install_the_pin
E   AssertionError: assert ({'python': [..., ['24.22.3']) == ({'python': [..., ['24.22.3'])
E     
E     At index 0 diff: {'python': ['24.22.2'], 'rust': ['24.22.3']} != {'python': ['24.22.3'], 'rust': ['24.22.3']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_node_runtime_lockstep.py::TestNodePin::test_the_agent_images_install_the_pin
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `Dockerfile` was copied back and compared byte-identical:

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

- **Tests the item.** The agent images install the pin.
- **Real path.** The repository's own files, read as the platform reads them: `.nvmrc`, `.node-version`, `.github/workflows/*.yml`, the CDK stacks under `lib/`, the agent images' Dockerfiles and the six packages' `package.json`; nothing mocked.
- **Not a tautology.** The expected versions are read from the pin (`.nvmrc`) and the test's literal floor, never from the file under check.
- **Fails on the break.** With the break (the python agent image installs another Node (24.22.2)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/214 on voc-lead's carry of voc-mp-c's a38cfe24e as 7.291.00 (tree ac537e10, at b2146e06e), the first record of this test: the Break, Red and Green above are this run's.
