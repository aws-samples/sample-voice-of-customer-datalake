---
item: 7.420.00
test: voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_pin_calls_name_no_workspace_while_runs_carry_none
digest: 2211bafdbd8048ca5a534bf41a0fae9b663be75be255d2fd5cb08bdb8d0a07cb
verdict: ACCEPT
evaluator: voc-eval/247
author: voc-mp-e/conductor-pin
sha: e88ced591
tree: fc207440a41c3c9cf86096a617f32f2c960140a4
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The conductor's pin calls are pinned as the migration's blocker clause assumes (7.391.00's review, voc-eval's should-fix): tests only, no behaviour change.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_pin_calls_name_no_workspace_while_runs_carry_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs`, `scripts` and root files were made equal to train 18's staged tree (the `tree` above, 7.431.00 staged at e88ced591), on Python 3.15.2. The author's tree was not edited.

## Break

The conductor's pin resolve names the run's workspace in its claims (`voc:workspace`), as 3g3-r will.

```diff
diff --git a/voc-datalake/lambda/agents/conductor/handler.py b/voc-datalake/lambda/agents/conductor/handler.py
--- a/voc-datalake/lambda/agents/conductor/handler.py
+++ b/voc-datalake/lambda/agents/conductor/handler.py
@@ -298,7 +298,7 @@
     """
     if not pins.addressed_groups(context) or not pins.passed_prototype_review(node.type, outcome, context):
         return context
-    remaining, resolved = pins.resolve_addressed(principal.agent_claims(agent), context)
+    remaining, resolved = pins.resolve_addressed({**principal.agent_claims(agent), 'voc:workspace': str(context.get(WORKSPACE_FIELD) or '')}, context)
     if resolved:
         store.append_event(agent['agent_id'], run_id, 'decision',
                            f'{node.title} passed: {resolved} tester pin(s) resolved.', node_id=node.id)
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py F       [100%]
voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py:71: in test_the_conductors_pin_calls_name_no_workspace_while_runs_carry_none
E   assert {'two claims ...r '')}"], ...} == {'two claims ...agent)'], ...}
E     
E     Omitting 7 identical items, use -vv to show
E     Differing items:
E     {'the resolve is handed those claims': ["{**principal.agent_claims(agent), 'voc:workspace': str(context.get(WORKSPACE_FIELD) or '')}"]} != {'the resolve is handed those claims': ['principal.agent_claims(agent)']}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py::test_the_conductors_pin_calls_name_no_workspace_while_runs_carry_none
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_conductor_run_claims_pin.py .       [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The conductor's pin calls name no workspace while runs carry none.
- **Real path.** The conductor's and the runtime's own source, read as the test reads it; nothing mocked.
- **Not a tautology.** The expected facts are the test's literals (each line present), not values the code computed.
- **Fails on the break.** With the break (the conductor's pin resolve names the run's workspace in its claims (`voc:workspace`), as 3g3-r will), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/247 on voc-lead's train 18 as 7.431.00 (at e88ced591, tree 0fc45ed8), the first record of this test at its landing number: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/247 on voc-lead's train 18 as 7.431.00 (at e88ced591, tree eb6a7f57): the commit review's should-fix corrected the test's docstring (verify checks a step's claimed artifacts), which moved its digest; the body, id and break are as before. The Break, Red and Green above are this run's.
- **Judged** by voc-eval/247 on voc-lead's train 18 as 7.431.00 (at e88ced591, tree fc207440), the first record of this test as it lands: the review rounds rewrote it to read the conductor as parsed calls and to pin the exact argument each call is handed (my 07:24 gap: a workspace merged into the claims). The Break, Red and Green above are this run's.
