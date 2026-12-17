---
item: 7.610.00
test: voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_under_the_freeze_a_grant_created_after_a_check_that_found_none_is_never_replaced
digest: da23e380ae7ec7c92e1577de6d74c611012ce9055121fcb285d1a5e20b4d4eaa
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 4eb4d7caf18563639092f51a545aad77e6f5cd79
tree: a3f426734f65a15a44601bb0b34ac19cccb45081
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3 on b- and the owner's follow-ups: M3's applied run no longer refuses under its own freeze, and a failed retention run names its error; M1 refuses while voc-projects' TTL is off, without ever closi…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_under_the_freeze_a_grant_created_after_a_check_that_found_none_is_never_replaced
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a check that found none writes over a grant stored since In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/mcp_oauth_store.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_store.py
@@ -45,1 +45,1 @@
-    condition: dict[str, Any] = {'ConditionExpression': 'attribute_not_exists(sk)'} if not exists else {
+    condition: dict[str, Any] = {'ConditionExpression': 'attribute_not_exists(sk) OR #kind = :grant', 'ExpressionAttributeNames': {'#kind': 'kind'}, 'ExpressionAttributeValues': {':grant': grants.KIND_OAUTH_GRANT}} if not exists else {
```

## Red

```
_ test_under_the_freeze_a_grant_created_after_a_check_that_found_none_is_never_replaced _
<scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py:109: in test_under_the_freeze_a_grant_created_after_a_check_that_found_none_is_never_replaced
    assert answer == (503, MOVING, COUNTED)
E   AssertionError: assert (200, {'redir...od=S256'}, []) == (503, {'succe..._the_check')])
E     
E     At index 0 diff: 200 != 503
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_under_the_freeze_a_grant_created_after_a_check_that_found_none_is_never_replaced
============================== 1 failed in 2.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace_reads.py::test_under_the_freeze_a_grant_created_after_a_check_that_found_none_is_never_replaced
============================== 1 passed in 2.40s ===============================
```

```
============================== 1 passed in 2.39s ===============================
```

```
============================== 1 passed in 2.42s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a check that found none writes over a grant stored since).
- **real_path**: it drives the product's own code (mcp_oauth_store.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert (200, {'redir...od=S256'}, []) == (503, {'succe..._the_check')]))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
