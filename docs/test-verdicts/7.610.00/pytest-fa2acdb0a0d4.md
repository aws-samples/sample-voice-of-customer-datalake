---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_pages_cap_is_under_half_a_sessions_input
digest: 7faac7e04dbc5e19da2343571e92b4da8451e5e8b0520426093940365ad1f32c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_pages_cap_is_under_half_a_sessions_input
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a cap past half a session In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -89,1 +89,1 @@
-MAX_FINDINGS_PAGES: Final = 4
+MAX_FINDINGS_PAGES: Final = 9
```

## Red

```
______________ test_the_pages_cap_is_under_half_a_sessions_input _______________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:244: in test_the_pages_cap_is_under_half_a_sessions_input
    assert (pages, chars) == (PAGES_CAP, PAGE_CHARS)
E   assert (9, 40000) == (4, 40000)
E     
E     At index 0 diff: 9 != 4
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_pages_cap_is_under_half_a_sessions_input
============================== 1 failed in 0.91s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_pages_cap_is_under_half_a_sessions_input
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.88s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a cap past half a session).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (9, 40000) == (4, 40000))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
