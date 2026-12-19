---
item: 7.208.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_queue_urls_region_is_read_from_it
digest: 07ea2b43d4c1a2cd1f660f3e6c86797e69f710aa6be768e282fdc708b51e7b32
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: e25cf614918ad899bc071cee3ad20432c762d71a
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

A fix to the csv_links DLQ redrive (7.204.00): it runs in its queue's region only. Before, its clients took the
profile's region or a `--region` default of `us-west-2`, whatever region the queue URL named, so an `--apply` could
write the same-named tables of another region while still deleting the queue's messages. Now the region is read from
the queue URL, in every shape AWS gives one. A `--region`, or the profile's own region, that names another region is
refused before the owner is asked or any client is made. So is a URL whose region cannot be read: it is never trusted
to the profile's. So is a profile that cannot be read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_queue_urls_region_is_read_from_it
```

Every run below is this command, run from the root of a scratch tree checked out at 46e47f43a (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

The host's region part is taken as it comes, without checking it is a region's name. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -442,3 +442,3 @@
         found = pattern.fullmatch(host)
-        if found and REGION_RE.fullmatch(found.group('region')):
+        if found:
             return found.group('region')
```

## Red

```
___________________ test_a_queue_urls_region_is_read_from_it ___________________
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:550: in test_a_queue_urls_region_is_read_from_it
    assert script.queue_region(url) is None, url
E   AssertionError: https://sqs.not-a-region.amazonaws.com/1/q
E   assert 'not-a-region' is None
E    +  where 'not-a-region' = <function queue_region at 0xfb8bd9f28040>('https://sqs.not-a-region.amazonaws.com/1/q')
E    +    where <function queue_region at 0xfb8bd9f28040> = <module 'redrive_csv_links' from '<scratch>/voc-datalake/scripts/retention/redrive_csv_links.py'>.queue_region
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_queue_urls_region_is_read_from_it
============================== 1 failed in 1.74s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_queue_urls_region_is_read_from_it
============================== 1 passed in 1.60s ===============================
```

```
============================== 1 passed in 1.70s ===============================
```

```
============================== 1 passed in 1.73s ===============================
```

## Reasons

- **tests_item**: every shape of SQS queue URL AWS gives (standard, `.cn`, FIPS, a VPC endpoint, dual-stack, the bare legacy host, any case, a port) names its region, and none is read from a host that is not an SQS endpoint, a lookalike or a host whose region part is no region's name.
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
