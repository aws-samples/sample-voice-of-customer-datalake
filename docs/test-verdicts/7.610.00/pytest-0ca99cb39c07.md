---
item: 7.610.00
test: voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_that_stops_still_names_the_ttl_off
digest: ecd2122ba851d5bbb637b23a3570146d158f4535377033cbe0732e525305dd1a
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_that_stops_still_names_the_ttl_off
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's 4eb4d7caf18563639092f51a545aad77e6f5cd79 (tree a3f42673), the gate's own pinned command. The author's tree was not edited.

## Break

a stop drops the TTL In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_cutover.py
+++ b/voc-datalake/scripts/workspaces/migrate_cutover.py
@@ -954,1 +954,1 @@
-return report(status, reason=reason, **_opening_stop_fields(kept), **told)
+return report(status, reason=reason, **_opening_stop_fields(kept), **shown)
```

## Red

```
____________ test_a_begun_step_7_that_stops_still_names_the_ttl_off ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py:280: in test_a_begun_step_7_that_stops_still_names_the_ttl_off
    assert report.get('ttl_warning') == 'projects_ttl_on'
E   AssertionError: assert None == 'projects_ttl_on'
E    +  where None = <built-in method get of dict object at 0xf934dfecd100>('ttl_warning')
E    +    where <built-in method get of dict object at 0xf934dfecd100> = {'status': 'refused', 'step': 'resume', 'applied': True, 'checked_at': '2026-12-07T22:00:00+00:00', ...}.get
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_that_stops_still_names_the_ttl_off
============================== 1 failed in 1.78s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_resume_switch.py::test_a_begun_step_7_that_stops_still_names_the_ttl_off
============================== 1 passed in 1.77s ===============================
```

```
============================== 1 passed in 1.77s ===============================
```

```
============================== 1 passed in 1.72s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.610.00's's rules, the one the break above breaks (a stop drops the TTL).
- **real_path**: it drives the product's own code (migrate_cutover.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion:  (AssertionError: assert None == 'projects_ttl_on')
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
