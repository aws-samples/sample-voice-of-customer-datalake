---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_findings_changed_between_pages_are_read_again_from_their_new_pages
digest: 7ae546b6c533f15d192f404c324ca1735675185fcd419001407c0fc2994ea2df
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_findings_changed_between_pages_are_read_again_from_their_new_pages
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

pages read before a change still count In the scratch tree:

```diff
--- a/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/gate_tools.py
@@ -513,2 +513,2 @@
-        if changed:   # (the shards changed since a page was read: its numbering is not this one's)
-            context.findings_pages_read = set()
+        if changed:   # (the shards changed since a page was read: its numbering is not this one's)
+            pass
```

## Red

```
___ test_findings_changed_between_pages_are_read_again_from_their_new_pages ____
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:513: in test_findings_changed_between_pages_are_read_again_from_their_new_pages
    assert (go.error, 'pages 1, 3 of 3 are unread' in go.text) == (True, True), go.text
E   AssertionError: write_gate_record refused: a GO rests on every finding: pages 3 of 3 are unread (read_findings with page)
E   assert (True, False) == (True, True)
E     
E     At index 1 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_findings_changed_between_pages_are_read_again_from_their_new_pages
============================== 1 failed in 0.68s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_findings_changed_between_pages_are_read_again_from_their_new_pages
============================== 1 passed in 0.65s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

```
============================== 1 passed in 0.65s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (pages read before a change still count).
- **real_path**: it drives the product's own code (gate_tools.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: write_gate_record refused: a GO rests on every finding: pages 3 of 3 are unread (read_findings with page))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
