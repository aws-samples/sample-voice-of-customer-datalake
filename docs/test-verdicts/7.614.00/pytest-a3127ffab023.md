---
item: 7.614.00
test: voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review
digest: 8343de9f6ed4845abe8638e710ece37cdfabd5c51f896de6c18376f9e43f7fb8
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review
```



## Break

The Registry's listing has no bedrock_refused.

```diff
diff --git a/voc-datalake/lambda/shared/agents_engineering_registry_routes.py b/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
--- a/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
+++ b/voc-datalake/lambda/shared/agents_engineering_registry_routes.py
@@ -243,7 +243,7 @@
     note says."""
     from engineering.model_choices import enabled_models, refused_models, retention_mode
 
-    return {'bedrock_enabled': enabled_models(env), 'bedrock_refused': refused_models(env),
+    return {'bedrock_enabled': enabled_models(env),  # voc-eval break
             'fable_retention_mode': retention_mode(env)}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py F         [100%]
voc-datalake/lambda/api/test/test_agents_engineering_models.py:117: in test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review
E   assert None == {'global.anthropic.claude-fable-5-2': "Fable needs this account's Bedrock data retention set to aws_review (Agent orch... with the switch on, inherit or default is set to aws_review; add -c engineeringFableRetention=false to only read it."}
E    +  where None = <built-in method get of dict object at 0xf485653f22c0>('bedrock_refused')
E    +    where <built-in method get of dict object at 0xf485653f22c0> = {'month': '2026-12', 'connection': '', 'cards': [{'kind': 'role', 'id': 'mapper', 'base_role': 'mapper', 'title': 'map...: ['global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-opus-5-5', 'global.anthropic.claude-sonnet-5-5'], ...}.get
FAILED voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `agents_engineering_registry_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.87s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

## Reasons

- **Tests the item.** Fable is listed greyed with why until the retention is aws review.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the Registry's listing has no bedrock_refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149 with 7.616.00 in the tree): the train moved this test's digest, and its earlier Break no longer places in today's file (the three model fields are built by one `_models` now). The Break is the same rule written against today's code; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
