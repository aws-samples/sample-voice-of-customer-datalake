---
item: 7.614.00
test: voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review
digest: 01687fa07b4f12f0099af6a2ec5270c3538b1182b88aa272819eee9340e3f9a5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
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
@@ -261,7 +261,7 @@
         stored = _role_models()
         made = [_with_model(with_skills(card, bundle), stored) for card in RegistryViews(*_engineering_client()).cards()]
         return {'month': month, 'connection': connection, 'cards': _role_cards(connection, month, stored=stored) + made,
-                'bedrock_enabled': _enabled_models(), 'bedrock_refused': _refused_models(), **_retention_mode(),
+                'bedrock_enabled': _enabled_models(), **_retention_mode(),  # voc-eval break
                 'kiro_credit_price_usd': _credit_price()}
     return _answered(read, 'the Registry could not be read: retry')
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py F         [100%]
voc-datalake/lambda/api/test/test_agents_engineering_models.py:117: in test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review
E   assert None == {'global.anthropic.claude-fable-5-2': "Fable needs this account's Bedrock data retention set to aws_review (Agent orch... with the switch on, inherit or default is set to aws_review; add -c engineeringFableRetention=false to only read it."}
E    +  where None = <built-in method get of dict object at 0xf32a525cb7c0>('bedrock_refused')
E    +    where <built-in method get of dict object at 0xf32a525cb7c0> = {'month': '2026-12', 'connection': '', 'cards': [{'kind': 'role', 'id': 'mapper', 'base_role': 'mapper', 'title': 'map...: ['global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-opus-5-5', 'global.anthropic.claude-sonnet-5-5'], ...}.get
FAILED voc-datalake/lambda/api/test/test_agents_engineering_models.py::test_fable_is_listed_greyed_with_why_until_the_retention_is_aws_review
========================= 1 failed, 1 warning in 0.94s =========================
```

## Green

After `agents_engineering_registry_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.94s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_agents_engineering_models.py .         [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

## Reasons

- **Tests the item.** Fable is listed greyed with why until the retention is aws review.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the Registry's listing has no bedrock_refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
