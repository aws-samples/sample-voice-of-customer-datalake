---
item: 7.204.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_each_audit_row_names_the_aws_identity_the_run_is_made_as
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

An operator's script redrives the `csv_links` batches lost to the processing DLQ, so each item's `also_in_files`
names the upload file again and an erasure of that item lists the file.
- Dry run by default: it writes and deletes nothing, and releases every message it held.
- `--apply` needs `--operator`, the operator's named `--profile` and a typed `redrive`. It then, per batch:
  - checks the batch's workspace again;
  - runs the processor's own conditional link writes, which create nothing;
  - records one `AUDIT#delete` row (counts and digests, the operator and the AWS identity);
  - only then deletes the message.
- A batch whose write, record or delete fails stays in the queue, and one run at a time holds a lock.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_each_audit_row_names_the_aws_identity_the_run_is_made_as
```

Every run below is this command, run from the root of a scratch tree checked out at 46e47f43a (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

The audit rows' reason names the whole AWS identity, as before the MUST-FIX: an assumed role's session name (often
the person's own address) goes into a row that is never erased. In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -375,3 +375,3 @@
         role = principal_role(principal)
-        reason = f'{REDRIVE_REASON}; run as {role}' if role else REDRIVE_REASON
+        reason = f'{REDRIVE_REASON}; run as {principal}' if principal else REDRIVE_REASON
         for index, held in enumerate(keep):
```

## Red

```
________ test_each_audit_row_names_the_aws_identity_the_run_is_made_as _________
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:485: in test_each_audit_row_names_the_aws_identity_the_run_is_made_as
    assert row['reason'].endswith('; run as assumed-role/VocOperators')
E   AssertionError: assert False
E    +  where False = <built-in method endswith of str object at 0xe7571e5888f0>('; run as assumed-role/VocOperators')
E    +    where <built-in method endswith of str object at 0xe7571e5888f0> = 'the processing DLQ redrive of a csv_links batch (scripts/retention/redrive_csv_links.py); run as arn:aws:sts::123456789012:assumed-role/VocOperators/jane.doe@example.com'.endswith
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_each_audit_row_names_the_aws_identity_the_run_is_made_as
============================== 1 failed in 3.16s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_each_audit_row_names_the_aws_identity_the_run_is_made_as
============================== 1 passed in 2.82s ===============================
```

```
============================== 1 passed in 2.83s ===============================
```

```
============================== 1 passed in 2.86s ===============================
```

## Reasons

- **tests_item**: each audit row's reason names the AWS role the run is made as, and only the role: for an assumed role
  whose session name is the person's address, the row keeps `assumed-role/<role>` and holds no part of the address.
  The row is never erased, so it must hold no personal data (D5).
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
