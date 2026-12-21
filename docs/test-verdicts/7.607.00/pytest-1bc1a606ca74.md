---
item: 7.607.00
test: voc-datalake/lambda/shared/test/test_model_config.py::TestAllowlistLockstep::test_cdk_agent_only_models_match_python
digest: 91febd5f8c3bc40d9086a4270e939110898fea8d77ccd81d945b6eb9229bf6d6
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: b737a8ada2cba6f5487fe5806c9c6a3db1b48354
tree: febaa49ff8b5a842676987f24417834e5cd11cc2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering model plan (the owner's item of 2026-12-14; train 61, voc-lead's 13:51 and 14:11).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_model_config.py::TestAllowlistLockstep::test_cdk_agent_only_models_match_python
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 61, f2bcc5d58 (tree a3204a8a), the gate's own pinned command. The author's tree was not edited.

## Break

The CDK's agents-only grant list gains Opus 5.5, one model more than the harness's AGENT_ONLY_MODEL_IDS. In the scratch tree:

```diff
--- a/voc-datalake/lib/utils/model-allowlist.ts
+++ b/voc-datalake/lib/utils/model-allowlist.ts
@@ -98,1 +98,1 @@
-export const AGENT_ONLY_MODEL_IDS: readonly string[] = ['global.anthropic.claude-fable-5-2'];
+export const AGENT_ONLY_MODEL_IDS: readonly string[] = ['global.anthropic.claude-fable-5-2', 'global.anthropic.claude-opus-5-5'];  // voc-eval2 break
```

## Red

```
________ TestAllowlistLockstep.test_cdk_agent_only_models_match_python _________
<scratch>/voc-datalake/lambda/shared/test/test_model_config.py:241: in test_cdk_agent_only_models_match_python
    assert set(re.findall(r"'(global\.anthropic\.[^']+)'", block)) == AGENT_ONLY_MODEL_IDS
E   AssertionError: assert {'global.anth...ude-opus-5-5'} == frozenset({'g...e-fable-5-2'})
E     
E     Extra items in the left set:
E     'global.anthropic.claude-opus-5-5'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_model_config.py::TestAllowlistLockstep::test_cdk_agent_only_models_match_python
============================== 1 failed in 1.24s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_model_config.py::TestAllowlistLockstep::test_cdk_agent_only_models_match_python
============================== 1 passed in 1.35s ===============================
```

```
============================== 1 passed in 1.36s ===============================
```

```
============================== 1 passed in 1.36s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 61 (the engineering model plan and the plan check)'s rules, the one the break above breaks (the CDK's agents-only grant list gains Opus 5.5, one model more than the harness's AGENT_ONLY_MODEL_IDS).
- **real_path**: it drives the product's own code (model-allowlist.ts) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert set(re.findall(...block)) == AGENT_ONLY_MODEL_IDS, in the test function.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree febaa49f at b737a8ada2cba6f5487fe5806c9c6a3db1b48354 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
