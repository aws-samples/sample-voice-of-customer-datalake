---
item: 7.329.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_caller_with_no_subject_owns_no_list[empty]
digest: 3c7c5111e3ec9d10b8ed1b9febf4c933f8b60ac36120ab766965069ec1620faa
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-e/author
sha: c92ac348ab54b355f2b520c35aca205fe040abac
tree: f9877e613d9b0839a347874122bdcdf655a64535
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.292.00's follow-ups: a list that names no maker fails closed (no one's but an administrator's), a caller with no subject owns no list, and an ask reads its lists through the same owner check as every route (`own_lists`), an administrator writing to a user's list wherever it is named.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_caller_with_no_subject_owns_no_list[empty]'
```

## Break

A caller with no subject no longer refused: `if not caller or any(…)` made `if any(…)` in `shared/participants_access.py` `refuse_others_lists`. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_access.py b/voc-datalake/lambda/shared/participants_access.py
index 8c3985d2f..24ca8d31c 100644
--- a/voc-datalake/lambda/shared/participants_access.py
+++ b/voc-datalake/lambda/shared/participants_access.py
@@ -71,7 +71,7 @@ def refuse_others_lists(event: dict[str, Any], lists: Iterable[Mapping[str, Any]
     if api.is_admin(event):
         return
     caller = api.get_caller_subject(event)
-    if not caller or any(item.get('created_by') != caller for item in lists):
+    if any(item.get('created_by') != caller for item in lists):
         raise NotFoundError(LIST_NOT_FOUND)
 
 
```

## Red

The test file run on this break (1 of 21 red, this one); this test's section, red at its own assertion:

```
______________ test_a_caller_with_no_subject_owns_no_list[empty] _______________
voc-datalake/lambda/api/test/test_participants_email_probes.py:342: in test_a_caller_with_no_subject_owns_no_list
    pytest.raises(NotFoundError):
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE NotFoundError

FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_caller_with_no_subject_owns_no_list[empty]
========================= 1 failed, 20 passed in 3.19s =========================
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

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.39s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.38s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.39s ===============================
```

## Reasons

A caller whose subject is empty owns no list, even a legacy one with no maker (whose `None` would otherwise match). Red when the empty subject is no longer refused.
