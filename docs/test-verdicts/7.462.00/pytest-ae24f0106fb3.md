---
item: 7.462.00
test: voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentWithAnEmptyOwner::test_a_null_owner_is_no_owner_too
digest: 5d6e9abac4e588091f8756c766421786edbb468075c8c310fbd9a4b45df969de
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-j/author
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

An erasure by email turns off every agent that ran as the person and clears its owner; the administrator who turns such an agent on again becomes its owner, and no run of an ownerless agent starts.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentWithAnEmptyOwner::test_a_null_owner_is_no_owner_too
```

## Break

In `voc-datalake/lambda/jobs/retention/person_fields.py`, `condition = ('#owner_name = :read AND (attribute_not_exists(#owner) OR attribute_type(#owner, :null) '; 'OR #owner = :empty)'); values.update({':null': 'NULL', ':empty': ''})` became `condition = '#owner_name = :read AND (attribute_not_exists(#owner) OR #owner = :empty)'  # voc-eval3 break; values.update({':empty': ''})`. In my scratch tree at train 28's frozen sha (f8fa1920e, voc-mp-work's HEAD with voc-lead's four landing fixes staged, tree b769940a); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/person_fields.py b/voc-datalake/lambda/jobs/retention/person_fields.py
index fa9e8ca31..7df209787 100644
--- a/voc-datalake/lambda/jobs/retention/person_fields.py
+++ b/voc-datalake/lambda/jobs/retention/person_fields.py
@@ -284,9 +284,8 @@ def _turned_off(view: Any, key: dict[str, str], field: str, value: str) -> bool:
     values: dict[str, Any] = {':false': False, ':read': value}
     condition = '#owner = :read'
     if field != 'owner_sub':
-        condition = ('#owner_name = :read AND (attribute_not_exists(#owner) OR attribute_type(#owner, :null) '
-                     'OR #owner = :empty)')
-        values.update({':null': 'NULL', ':empty': ''})
+        condition = '#owner_name = :read AND (attribute_not_exists(#owner) OR #owner = :empty)'  # voc-eval3 break
+        values.update({':empty': ''})
     try:
         view.update_item(key, UpdateExpression=('SET #enabled = :false, #paused = :false '
                                                 'REMOVE #owner, #owner_name, #paused_at, #paused_by'),
```

## Red

The test file run on this break; its section, red at its own assertion:

```
________ TestAnAgentWithAnEmptyOwner.test_a_null_owner_is_no_owner_too _________
voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py:214: in test_a_null_owner_is_no_owner_too
    assert _off_and_ownerless(_meta(agents)) == OFF
E   assert (True, True, ...e, True, True) == (False, False... False, False)
E     
E     At index 0 diff: True != False
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py::TestAnAgentWithAnEmptyOwner::test_a_null_owner_is_no_owner_too
========================= 1 failed, 14 passed in 3.49s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.51s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_agent_owner_erasure.py .    [100%]

============================== 1 passed in 0.48s ===============================
```

## Reasons

An edit of an ownerless agent stores ``owner_sub`` as NULL (the store's set_clause). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 07:0x and 10:2x (12-08) lines and voc-eval's B2a in voc-lead.md) and run again here.
