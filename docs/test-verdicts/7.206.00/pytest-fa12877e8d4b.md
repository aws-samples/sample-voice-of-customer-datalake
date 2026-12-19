---
item: 7.206.00
test: voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_only_a_roles_name_is_kept_of_an_aws_principal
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

Two fixes to the csv_links DLQ redrive (7.204.00), landed as 7.206.00. First, the run lock is renewed every 10 minutes on the wall clock, and a lock taken over or not renewable stops the run, its unreached batches left in the queue. Second, the MUST-FIX: the audit row, which is never erased, holds no personal data. `--operator` must be an id (a user sub or a role name), never an e-mail, and is refused before the owner is asked or any AWS client is made. Of the AWS identity only the role is kept, never a session or user name. A run that failed a batch, lost one to its hold or lost its lock exits 1.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_only_a_roles_name_is_kept_of_an_aws_principal
```

Every run below is this command, run from the root of a scratch tree checked out at 46e47f43a (the carry's base) whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carried staged tree (`diff -rq` empty). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. Before the breaks the file's 16 tests passed there. The author's
tree was not edited.

## Break

Any principal keeps its name, an IAM user's included (which may be a person's address). In the scratch tree:

```diff
--- a/voc-datalake/scripts/retention/redrive_csv_links.py
+++ b/voc-datalake/scripts/retention/redrive_csv_links.py
@@ -416,3 +416,3 @@
     # (a role may be named like an address: kept only if it is an id, by the same rule as --operator)
-    if kind in ('assumed-role', 'role') and role and '@' not in role and one_off_cli.OPERATOR_ID_RE.fullmatch(role):
+    if role:
         return f'{kind}/{role}'
```

## Red

```
______________ test_only_a_roles_name_is_kept_of_an_aws_principal ______________
<scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py:496: in test_only_a_roles_name_is_kept_of_an_aws_principal
    assert script.principal_role('arn:aws:sts::123456789012:assumed-role/jane@example.com/s') == ''
E   AssertionError: assert 'assumed-role...e@example.com' == ''
E     
E     + assumed-role/jane@example.com
FAILED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_only_a_roles_name_is_kept_of_an_aws_principal
============================== 1 failed in 1.85s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_redrive_csv_links_script.py::test_only_a_roles_name_is_kept_of_an_aws_principal
============================== 1 passed in 1.69s ===============================
```

```
============================== 1 passed in 1.74s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

## Reasons

- **tests_item**: what an audit row keeps of the AWS identity is its role (`assumed-role/<role>` or `role/<role>`, the path dropped), never an assumed role's session name, a user's name, a federated user's, or a role named like an address: those keep nothing.
- **real_path**: the script's own `run`, `scan`, `apply_one` and `main` run over moto's SQS queue and DynamoDB
  tables, with the processor's own link writes (`shared/csv_links.link_batch`), audit row (`record_delete_once`) and
  lock (`put_free_lock`). The faked parts are only the edges: the clock, the store's refusals and the STS identity.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected counts, keys, kinds and texts are the test's literals or rows read back from the
  tables, not values the script computed.
- **stable_3x**: three green runs, each alone. The clock is injected (no sleep, no wall-clock limit).
- **runs_in_gate**: a module-level `test_` function in `lambda/shared/test/` under the testpaths, with no skip mark.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
