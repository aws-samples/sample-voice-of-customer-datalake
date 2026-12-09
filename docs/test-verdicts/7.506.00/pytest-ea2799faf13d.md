---
item: 7.506.00
test: voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_an_address_only_as_a_customer_contact_is_found_and_removed_in_its_own_place
digest: b14c281aad92088ebfa13a5a54df01bd5a17281edee2fbb8fdd9af1a4ef98e7c
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B4b (voc-mp-g's design, ~/reports/voc-mp-g-b4b-design.md; on 7.494.00): a workspace's own erasure by email walks its boards.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_an_address_only_as_a_customer_contact_is_found_and_removed_in_its_own_place
```

## Break

In `voc-datalake/lambda/jobs/retention/boards.py`, `return row.get('reporter_email') in wanted, contact in wanted` became `return row.get('reporter_email') in wanted, False  # voc-eval3 break`. In my scratch tree at train 35's frozen sha (033a5de5f) with the landing fix staged (tree 44e0391e, the staged file copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/boards.py b/voc-datalake/lambda/jobs/retention/boards.py
--- a/voc-datalake/lambda/jobs/retention/boards.py
+++ b/voc-datalake/lambda/jobs/retention/boards.py
@@ -214,7 +214,7 @@
     if not is_support(row):
         fields = row.get('fields')
         contact = fields.get(_CONTACT) if isinstance(fields, Mapping) else None
-        return row.get('reporter_email') in wanted, contact in wanted
+        return row.get('reporter_email') in wanted, False  # voc-eval3 break
     return row.get('email') in wanted, row.get(_CONTACT) in wanted
 
 
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_an_address_only_as_a_customer_contact_is_found_and_removed_in_its_own_place _
voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py:126: in test_an_address_only_as_a_customer_contact_is_found_and_removed_in_its_own_place
    assert (meta['reporter_email'], meta['fields']) == (OTHER, {'customer': 'Example'})
E   AssertionError: assert ('kai@example...': 'Example'}) == ('kai@example...': 'Example'})
E     
E     At index 1 diff: {'contact_email': 'rhea@example.com', 'customer': 'Example'} != {'customer': 'Example'}
E     Use -v to get more diff

FAILED voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py::test_an_address_only_as_a_customer_contact_is_found_and_removed_in_its_own_place
========================= 1 failed, 5 passed in 1.35s ==========================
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

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.46s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.44s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_board_own_workspace_erasure.py . [100%]

============================== 1 passed in 0.44s ===============================
```

## Reasons

The address only as the request's ``fields.contact_email`` and the +1's ``contact_email``, erased in another spelling: the walk's own matching finds both, each loses that field, and the reporter and supporter stay. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged GO by another evaluator on the helper's own commit; these breaks are mine, written here on the carried code.
