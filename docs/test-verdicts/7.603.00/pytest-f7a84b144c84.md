---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_lost_connection_mid_write_back_keeps_its_counts
digest: cac4b33ac33e2fc797def94eec7698d259ae5a981cec934d5c7f8ecbd2a649d4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: a21d6448c
tree: e11753dcf04c1787d0ce212e5520c8bbcd665b41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_lost_connection_mid_write_back_keeps_its_counts
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The write-back catches only ClientError again, so botocore's lost connection escapes instead of stopping with its code and the counts so far. In the scratch tree:.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_rollback.py b/voc-datalake/scripts/workspaces/migrate_rollback.py
--- a/voc-datalake/scripts/workspaces/migrate_rollback.py
+++ b/voc-datalake/scripts/workspaces/migrate_rollback.py
@@ -470,7 +470,7 @@
                 transact(TransactItems=write_back_items(entry, table=participants_table, default=default,
                                                         holder=holder, at=now().isoformat(), key=digest_key),
                          ClientRequestToken=token)
-            except (ClientError, BotoCoreError) as error:   # a lost connection too: the counts so far kept
+            except ClientError as error:  # voc-eval2 break
                 if not isinstance(error, ClientError) or not cancelled_by_condition(error, 0):
                     return {**counts, 'error_code': str(m1.s0.error_code(error))}
                 counts['unsubscribes_already'] += 1
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py F  [100%]
voc-datalake/scripts/workspaces/migrate_rollback.py:470: in write_back
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:298: in transact
E   botocore.exceptions.EndpointConnectionError: Could not connect to the endpoint URL: "https://dynamodb.example.invalid"
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py:307: in test_a_lost_connection_mid_write_back_keeps_its_counts
voc-datalake/lambda/shared/test/migrate_scripts.py:227: in answered
E   AssertionError: a lost connection: EndpointConnectionError escaped instead of an answer: Could not connect to the endpoint URL: "https://dynamodb.example.invalid"
FAILED voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py::test_a_lost_connection_mid_write_back_keeps_its_counts
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `migrate_rollback.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_rollback_unsubscribes.py .  [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the write-back catches only ClientError again, so botocore's lost connection escapes instead of stopping with its code and the counts so far.).
- **real_path**: it drives the product's own code (migrate_rollback.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: AssertionError('a lost connection: EndpointConnectionError escaped instead of an answer: ...') raised by name inside the helper answered() (migrate_scripts.py); the test's own assert counts == {...} is not reached
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.610.00's final carry (at a21d6448c, tree e11753dc), for its own evaluator, voc-eval2: train 7.610.00's final carry edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
