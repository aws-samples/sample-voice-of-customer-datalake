---
item: 7.610.00
test: voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_reads_the_grant_it_would_replace
digest: cd42b8e66825a6f48c6cb5db508e33b14a35188b046cc9ed82d35bbdd9f1a391
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_reads_the_grant_it_would_replace
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the grant never read In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
@@ -138,2 +138,2 @@
-    if state is not None and not state.frozen:
-        return None
+    if True:
+        return None
```

## Red

```
_______ test_under_the_freeze_a_consent_reads_the_grant_it_would_replace _______
<scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace.py:142: in test_under_the_freeze_a_consent_reads_the_grant_it_would_replace
    assert (status, len(reads)) == (200, 1), body
E   AssertionError: {'redirect_to': 'https://voc-example.auth.us-east-1.amazoncognito.com/oauth2/authorize?response_type=code&client_id=ki....com%2Fv1%2Fmcp%2Fglobal%2Fread&code_challenge=7w_YNF9DSfIdPf_pRjSq646_kPr-2-o9NAl16JGghdM&code_challenge_method=S256'}
E   assert (200, 0) == (200, 1)
E     
E     At index 1 diff: 0 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_reads_the_grant_it_would_replace
============================== 1 failed in 2.41s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_reads_the_grant_it_would_replace
============================== 1 passed in 2.35s ===============================
```

```
============================== 1 passed in 2.43s ===============================
```

```
============================== 1 passed in 2.50s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the grant never read).
- **real_path**: it drives the product's own code (mcp_oauth_consent_routes.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: {'redirect_to': 'https://voc-example.auth.us-east-1.amazoncognito.com/oauth2/authorize?response_type=code&client_id=ki....com%2Fv1%2Fm)
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
