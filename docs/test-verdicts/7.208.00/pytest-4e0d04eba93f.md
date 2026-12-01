---
item: 7.208.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_queue_urls_region_is_read_from_it
digest: 0a62f778b0e9c75253900106c40f2033a587082b61135a5802f03183e6feca44
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 46e47f43a
tree: e6d8c6705ce21374583c3e625533f5f197c72433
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
E    +  where 'not-a-region' = <function queue_region at 0xfd9579a7c7d0>('https://sqs.not-a-region.amazonaws.com/1/q')
E    +    where <function queue_region at 0xfd9579a7c7d0> = <module 'redrive_csv_links' from '<scratch>/voc-datalake/scripts/retention/redrive_csv_links.py'>.queue_region
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_queue_urls_region_is_read_from_it
============================== 1 failed in 0.47s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_a_queue_urls_region_is_read_from_it
============================== 1 passed in 0.43s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.40s ===============================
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
