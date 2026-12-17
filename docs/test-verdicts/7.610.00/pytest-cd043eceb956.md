---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_newer_gate_record_past_the_runs_first_thousand_keys_is_read_first_never_the_older_alone
digest: 56ec1ef9f4953986de80d1e557983cdb47e846e09fd0aa8450dd0e137e79c351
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_newer_gate_record_past_the_runs_first_thousand_keys_is_read_first_never_the_older_alone
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

each prefix read to its first page only In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/coordinator.py
@@ -175,1 +175,1 @@
-        found += run_keys(context, prefix, cap + 1 - len(found))
+        found += run_keys(context, prefix, min(1000, cap + 1 - len(found)))
```

## Red

```
_ test_a_newer_gate_record_past_the_runs_first_thousand_keys_is_read_first_never_the_older_alone _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py:87: in test_a_newer_gate_record_past_the_runs_first_thousand_keys_is_read_first_never_the_older_alone
    assert [view['verdict'] for view in json.loads(_block(read.text))] == ['GO', 'NO-GO']
E   AssertionError: assert ['NO-GO'] == ['GO', 'NO-GO']
E     
E     At index 0 diff: 'NO-GO' != 'GO'
E     Right contains one more item: 'NO-GO'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_newer_gate_record_past_the_runs_first_thousand_keys_is_read_first_never_the_older_alone
============================== 1 failed in 0.89s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_reads_paged.py::test_a_newer_gate_record_past_the_runs_first_thousand_keys_is_read_first_never_the_older_alone
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.84s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (each prefix read to its first page only).
- **real_path**: it drives the product's own code (coordinator.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert ['NO-GO'] == ['GO', 'NO-GO'])
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
