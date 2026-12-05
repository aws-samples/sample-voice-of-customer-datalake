---
item: 7.329.00
test: voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
```

## Break

An ask's lists no longer read through `own_lists`: the call in `shared/participants_ask_routes.py` `_recipients` replaced by `pass`. In my scratch tree at the train's tip (c92ac348a, the same code as voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/participants_ask_routes.py b/voc-datalake/lambda/shared/participants_ask_routes.py
index ccf9d41e8..df2541324 100644
--- a/voc-datalake/lambda/shared/participants_ask_routes.py
+++ b/voc-datalake/lambda/shared/participants_ask_routes.py
@@ -209,7 +209,7 @@ def _recipients(table: Any, body: Mapping[str, Any], event: dict[str, Any]) -> l
     measured through ``too_many_recipients`` against the sender's cap."""
     list_ids = id_list(body.get('list_ids'), 'list_ids', LIST_PREFIX, MAX_LIST_IDS)
     person_ids = id_list(body.get('person_ids'), 'person_ids', PERSON_PREFIX, MAX_RECIPIENTS)
-    own_lists(event, table, list_ids)
+    pass
     ordered: dict[str, None] = {}
     for list_id in list_ids:
         ordered.update(dict.fromkeys(member_ids(table, list_id, limit=MAX_RECIPIENTS + 1, workspace=None)))
```

## Red

The test file run on this break (2 of 21 red); this test's section, red at its own assertion:

```
_______ test_a_list_that_names_no_maker_is_no_ones_but_an_administrators _______
voc-datalake/lambda/api/test/test_participants_email_probes.py:326: in test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
    assert (status, answer.get('error')) == (404, 'List not found'), (method, path)
E   AssertionError: ('POST', '/participants/asks')
E   assert (400, 'no_recipients') == (404, 'List not found')
E     
E     At index 0 diff: 400 != 404
E     Use -v to get more diff

FAILED voc-datalake/lambda/api/test/test_participants_email_probes.py::test_a_list_that_names_no_maker_is_no_ones_but_an_administrators
========================= 2 failed, 19 passed in 3.13s =========================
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

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 1.01s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_participants_email_probes.py .         [100%]

============================== 1 passed in 0.80s ===============================
```

## Reasons

A legacy list with no `created_by`, named by a user at every write (an ask included), is answered as an unknown list, while an administrator still reaches it. Real API handler, moto. Red when the ask's lists skip the owner check: the user's ask sends to it.
