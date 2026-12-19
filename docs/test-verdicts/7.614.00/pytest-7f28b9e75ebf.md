---
item: 7.614.00
test: voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_fables_agreement_is_accepted_only_when_not_available_and_read_back
digest: de16db72a4ebfc305eac5b168ae410275876ab2fa2b9c81beac1f7741700d6e1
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_fables_agreement_is_accepted_only_when_not_available_and_read_back
```



## Break

The agreement is accepted again when available.

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
--- a/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
+++ b/voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py
@@ -376,8 +376,7 @@
     availability read back, with whether the create was sent and returned (that alone says "accepted"); an offer
     without a token is left unaccepted, read back as it is. A read-back that fails after the create is
     ``_AfterCreate``. No call starts under the run's last seconds (``sleep``, a ``RunPace``)."""
-    if _availability(client, model_id, sleep) == AVAILABLE:
-        return AVAILABLE, False
+    _availability(client, model_id, sleep)  # voc-eval break
     _before_call(sleep, "listing Fable's agreement offers")
     offers = client.list_foundation_model_agreement_offers(modelId=model_id).get('offers', [])
     token = offers[0].get('offerToken') if offers else None
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py F      [100%]
voc-datalake/lambda/custom_resources/test/test_fable_retention.py:481: in test_fables_agreement_is_accepted_only_when_not_available_and_read_back
E   AssertionError: assert 'create_foundation_model_agreement' not in ['get_account_data_retention', 'get_account_data_retention', 'get_foundation_model_availability', 'list_foundation_model_agreement_offers', 'create_foundation_model_agreement', 'get_foundation_model_availability']
E    +  where ['get_account_data_retention', 'get_account_data_retention', 'get_foundation_model_availability', 'list_foundation_model_agreement_offers', 'create_foundation_model_agreement', 'get_foundation_model_availability'] = names()
E    +    where names = <custom_resources.test.test_fable_retention.FakeBedrock object at 0xf4e51e2e96d0>.names
FAILED voc-datalake/lambda/custom_resources/test/test_fable_retention.py::test_fables_agreement_is_accepted_only_when_not_available_and_read_back
========================= 1 failed, 1 warning in 0.25s =========================
```

## Green

After `fable_retention.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.21s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_retention.py .      [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** Fables agreement is accepted only when not available and read back.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the agreement is accepted again when available), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
