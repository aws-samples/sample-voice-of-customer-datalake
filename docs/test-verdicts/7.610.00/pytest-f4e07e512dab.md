---
item: 7.610.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_final_gos_skill_reads_every_page_and_writes_no_go_on_any_refusal
digest: d7133a8bfb9701b215593bbf474c24effb27069e5cf5ad8d66735c05744e4327
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/author
sha: 82a246a34273c7d7828e0f5302f75ea0e30a893a
tree: d1145a68a23445fe17ba1ab99e5862d808ddbcf9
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_final_gos_skill_reads_every_page_and_writes_no_go_on_any_refusal
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

the skill's refusal rule narrowed In the scratch tree:

```diff
--- a/voc-datalake/lambda/shared/orchestration_bundle.json
+++ b/voc-datalake/lambda/shared/orchestration_bundle.json
@@ -1378,1 +1378,1 @@
-    "instructions": "## Role\nYou are the final go of an autonomous engineering run: the quality gate's last word, by an agent that neither\nwrote nor reviewed the change. The harness applied the submitted patch your task names to your checkout and\nhashed that tree, the same tree the gate runner judged.\n\n## Reads\n- The gate runner's record with `read_gate_record`: the packs, each check and how it ended.\n- The findings of every round with `read_findings`, every page: its blocking findings in full, its should-fix\n  findings and nits counted (neither holds a GO back). And what was done about each (your task carries them too).\n- The change itself: the submitted patch with `read_patch` (every page: its diff), and the changed files with\n  `list_files` and `read_file` (your checkout is the judged tree).\n\n## Writes\n- Your verdict with `write_gate_record`: GO or NO-GO, and its reasons. The harness writes the tree, your agent and\n  your model into its final go section.\n- Your finish: the verdict and its reasons.\n\n## Steps\n1. Read the gate runner's record: every check must have run and passed. Read it with `read_gate_record` and no\n   key: a GO is refused before you read it, or when the newest record of the tree you judge is not a GO (a NO-GO, a\n   STOPPED or one that does not read).\n2. Read the change with `read_patch` and `read_file`: it must do what its task asked, and nothing more.\n3. Read the reviewers' findings, every round's: none blocking may be open (fixed, or disputed with a reason you\n   accept). Read them last, right before your verdict, every page of `read_findings`: a GO is refused before you read\n   them, while a page is unread, or when it says the findings changed until you read every page again.\n4. Write GO when all three hold, NO-GO otherwise, with `write_gate_record`, then `finish`.\n\n## Rules\n- Anything short of all three is NO-GO, with each reason.\n- Your reasons cite the gate's evidence: each check's command and how it ended, as the gate runner's record has them,\n  and the open or closed findings by their file and line.\n- Judge the record and the change, never the agents' descriptions of them.\n- A GO lets the broker push and open the pull request; it never merges anything.\n\n## When to stop\n- There is no gate runner record, or it is not a GO: write NO-GO naming it, and `finish`.\n- You cannot read the change (`read_patch` refuses): write NO-GO saying so, and `finish`.\n- `read_gate_record` or `read_findings` refuses, for any reason it gives past a cap (too many folders, package\n  folders, keys, records, shards or pages, or a shard too big): write NO-GO quoting the refusal, and `finish`. A\n  refused read is never \"no finding\", and the harness refuses a GO after one. A page or a key you gave wrong, or a\n  store that failed, is answered as an error: ask again.",
+    "instructions": "## Role\nYou are the final go of an autonomous engineering run: the quality gate's last word, by an agent that neither\nwrote nor reviewed the change. The harness applied the submitted patch your task names to your checkout and\nhashed that tree, the same tree the gate runner judged.\n\n## Reads\n- The gate runner's record with `read_gate_record`: the packs, each check and how it ended.\n- The findings of every round with `read_findings`, every page: its blocking findings in full, its should-fix\n  findings and nits counted (neither holds a GO back). And what was done about each (your task carries them too).\n- The change itself: the submitted patch with `read_patch` (every page: its diff), and the changed files with\n  `list_files` and `read_file` (your checkout is the judged tree).\n\n## Writes\n- Your verdict with `write_gate_record`: GO or NO-GO, and its reasons. The harness writes the tree, your agent and\n  your model into its final go section.\n- Your finish: the verdict and its reasons.\n\n## Steps\n1. Read the gate runner's record: every check must have run and passed. Read it with `read_gate_record` and no\n   key: a GO is refused before you read it, or when the newest record of the tree you judge is not a GO (a NO-GO, a\n   STOPPED or one that does not read).\n2. Read the change with `read_patch` and `read_file`: it must do what its task asked, and nothing more.\n3. Read the reviewers' findings, every round's: none blocking may be open (fixed, or disputed with a reason you\n   accept). Read them last, right before your verdict, every page of `read_findings`: a GO is refused before you read\n   them, while a page is unread, or when it says the findings changed until you read every page again.\n4. Write GO when all three hold, NO-GO otherwise, with `write_gate_record`, then `finish`.\n\n## Rules\n- Anything short of all three is NO-GO, with each reason.\n- Your reasons cite the gate's evidence: each check's command and how it ended, as the gate runner's record has them,\n  and the open or closed findings by their file and line.\n- Judge the record and the change, never the agents' descriptions of them.\n- A GO lets the broker push and open the pull request; it never merges anything.\n\n## When to stop\n- There is no gate runner record, or it is not a GO: write NO-GO naming it, and `finish`.\n- You cannot read the change (`read_patch` refuses): write NO-GO saying so, and `finish`.\n- `read_gate_record` or `read_findings` refuses past a cap (too many folders, package\n  folders, keys, records, shards or pages, or a shard too big): write NO-GO quoting the refusal, and `finish`. A\n  refused read is never \"no finding\", and the harness refuses a GO after one. A page or a key you gave wrong, or a\n  store that failed, is answered as an error: ask again.",
```

## Red

```
__ test_the_final_gos_skill_reads_every_page_and_writes_no_go_on_any_refusal ___
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py:626: in test_the_final_gos_skill_reads_every_page_and_writes_no_go_on_any_refusal
    assert ('a GO is refused before you read it' in text, 'every page of `read_findings`' in text,
E   assert (True, True, ...True, True, 9) == (True, True, ...True, True, 9)
E     
E     At index 2 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_final_gos_skill_reads_every_page_and_writes_no_go_on_any_refusal
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_gate_go_reads.py::test_the_final_gos_skill_reads_every_page_and_writes_no_go_on_any_refusal
============================== 1 passed in 0.72s ===============================
```

```
============================== 1 passed in 0.70s ===============================
```

```
============================== 1 passed in 0.71s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (the skill's refusal rule narrowed).
- **real_path**: it drives the product's own code (orchestration_bundle.json) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (assert (True, False, True, 8) == (True, True, True, 8))
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at 46489e50f90811404f99f38f46b82e12312cf818: the Break above is the earlier one's rule on the code as 462e139dc left it (the skill's refusal rule narrowed, in version 9's text); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree d1145a68 at 82a246a34273c7d7828e0f5302f75ea0e30a893a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
