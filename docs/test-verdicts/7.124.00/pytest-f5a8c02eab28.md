---
item: 7.124.00
test: voc-datalake/lambda/api/test/test_integrations_handler.py::TestWebscraperConfigsReservedNames::test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name
digest: 1fba23292d533a99c3a886ff794b22942463c4e8a94eb097e4b1f2ff1cab41f4
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 431b352de
tree: cd982b34f87cf574dff41eab9c5304ff18e91686
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The integrations route that saves the deployment's whole scraper list (`PUT /integrations/webscraper/credentials`)
now refuses a new scraper named `csv_upload` or `json_upload`, as `POST /scrapers` has since 7.109.00, with the
same 400 and words ("choose another name"), and writes nothing. Before this release that route saved such a name.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_integrations_handler.py::TestWebscraperConfigsReservedNames::test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name
```

The command was run on a scratch tree: origin 431b352de plus the change's staged lambda files (`api/integrations_handler.py`,
`api/scrapers_handler.py`, `shared/scraper_limits.py` and the test file), each checked byte-equal with `cmp` to the
staged copy. `-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

The route's new check is taken out of the save (the state before this release), in the scratch tree:

```diff
--- a/voc-datalake/lambda/api/integrations_handler.py
+++ b/voc-datalake/lambda/api/integrations_handler.py
@@ -718,7 +718,6 @@
 
     try:
         secrets = store.read()
-        _refuse_reserved_scraper_names(source, body, secrets)
 
         prefix = f"{source}_"
         for key, value in body.items():
```

## Red

```
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
collected 1 item

<scratch>/voc-datalake/lambda/api/test/test_integrations_handler.py F [100%]

=================================== FAILURES ===================================
_ TestWebscraperConfigsReservedNames.test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name _
<scratch>/voc-datalake/lambda/api/test/test_integrations_handler.py:274: in test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name
    assert (status, body.get('error'), written) == (400, f'The name "csv_upload" {self.REFUSED}', None)
E   assert (200, None, '...pload\\"}]"}') == (400, 'The na...r name', None)
E     
E     At index 0 diff: 200 != 400
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED <scratch>/voc-datalake/lambda/api/test/test_integrations_handler.py::TestWebscraperConfigsReservedNames::test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name
============================== 1 failed in 0.57s ===============================
```

## Green

Restored from a byte copy (`cmp` equal to the staged file), then three runs:

```
=========================== short test summary info ============================
PASSED <scratch>/voc-datalake/lambda/api/test/test_integrations_handler.py::TestWebscraperConfigsReservedNames::test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name
============================== 1 passed in 0.50s ===============================
```

```
=========================== short test summary info ============================
PASSED <scratch>/voc-datalake/lambda/api/test/test_integrations_handler.py::TestWebscraperConfigsReservedNames::test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name
============================== 1 passed in 0.47s ===============================
```

```
=========================== short test summary info ============================
PASSED <scratch>/voc-datalake/lambda/api/test/test_integrations_handler.py::TestWebscraperConfigsReservedNames::test_a_new_scraper_named_csv_upload_is_a_400_that_says_to_choose_another_name
============================== 1 passed in 0.45s ===============================
```

## Reasons

- **tests_item**: the test asserts what the administrator gets in one tuple: the status (400), the error's exact words
  (`The name "csv_upload" is reserved for whole-file uploads; choose another name`), and that nothing was written
  to the secret (`put_secret_value` not called). That is the release's promise for a new scraper on this route.
- **real_path**: the request goes through the integrations handler's own `update_credentials` route with a gateway
  event, and runs the real list checks and the shared `reserved_name_error`. The only fake is Secrets Manager (the
  stored value and the write), the AWS edge of the store.
- **fails_on_break**: with the new call removed, the route answers 200 and writes the list. The test fails at its
  own assertion (`At index 0 diff: 200 != 400`), not at collection.
- **not_tautology**: the expected status, words and "nothing written" are literals in the test (`REFUSED` is the
  test's own string), never values read from the code under test.
- **stable_3x**: three green runs, 1 passed each, with no sleep or clock.
- **runs_in_gate**: a method of a `Test…` class with no `__init__` in a `test/` folder under the pytest testpaths,
  with no skip or xfail mark. The brief resolves it.
