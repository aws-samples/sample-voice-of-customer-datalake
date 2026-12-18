---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_on_a_model_without_a_fallback_is_raised
digest: 5b8696975837bbf73300e57171a783146e52a9e2ee1c649cb13d1c6b0b79a3c0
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

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_on_a_model_without_a_fallback_is_raised
```



## Break

Opus has a fallback too.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -79,7 +79,7 @@
 REFUSALS: Final = frozenset({'refusal', 'content_filtered'})
 #: (7.607.00) The model a session goes on with, in a new conversation, when its own declines: Fable 5.2's is Opus 5.5
 #: (Bedrock has no server-side fallback). Thinking blocks never cross: the new conversation starts from the notes.
-FALLBACK: Final = {'global.anthropic.claude-fable-5-2': 'global.anthropic.claude-opus-5-5'}
+FALLBACK: Final = {'global.anthropic.claude-fable-5-2': 'global.anthropic.claude-opus-5-5', 'global.anthropic.claude-opus-5-5': 'global.anthropic.claude-sonnet-5-5'}  # voc-eval break
 #: (7.614.00) A Converse ``ValidationException`` or ``AccessDeniedException`` whose message names the account's data
 #: retention: Bedrock refusing a model the account's retention mode does not allow (Fable 5.2 below ``aws_review``,
 #: the mode lowered by hand after the deploy read it, say). The session has no recorded mode (AgentCore sets none), and
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:348: in test_a_retention_refusal_on_a_model_without_a_fallback_is_raised
E   Failed: DID NOT RAISE ClientError
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_a_retention_refusal_on_a_model_without_a_fallback_is_raised
========================= 1 failed, 1 warning in 0.20s =========================
```

## Green

After `converse_loop.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

## Reasons

- **Tests the item.** A retention refusal on a model without a fallback is raised.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (opus has a fallback too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
