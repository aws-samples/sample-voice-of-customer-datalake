---
item: 7.410.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_default_s_delete_could_not_reach_refuses_the_step[True-a-link-the-registry-does-not-hold]
digest: 9658127a46498196946c6b87772c5a489c6b5a05a343b4738b48f94f4f5246ad
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of the review links (the voc-projects wave, P3): each deployment review link and its registry row into default, the registry row put first.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_default_s_delete_could_not_reach_refuses_the_step[True-a-link-the-registry-does-not-hold]'
```

## Break

In `voc-datalake/scripts/workspaces/migration_links.py`, `raise Refused(UNREGISTERED_LINK)` became `raise Refused('voc_eval3_wrong_reason')`. In my scratch tree at train 18's frozen sha (a2c912d05) with the staged landing fix's nine files copied in from voc-mp-work's index (the tree above, 80f07eda); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_links.py b/voc-datalake/scripts/workspaces/migration_links.py
index da092e919..3a593b7a7 100644
--- a/voc-datalake/scripts/workspaces/migration_links.py
+++ b/voc-datalake/scripts/workspaces/migration_links.py
@@ -98,7 +98,7 @@ def check_row(item: Mapping[str, Any], state: LinkState) -> None:
     if not is_share_id(share_id):
         raise Refused(MALFORMED_ID)
     if share_id not in state.links:
-        raise Refused(UNREGISTERED_LINK)
+        raise Refused('voc_eval3_wrong_reason')
     registered = state.links[share_id]
     if str(item.get('pk', '')) != LINK_REGISTRY_PK and (
             item.get('sk') != SHARE_SK or any(item.get(name) != registered.get(name)
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_ test_a_link_default_s_delete_could_not_reach_refuses_the_step[True-a-link-the-registry-does-not-hold] _
voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py:140: in test_a_link_default_s_delete_could_not_reach_refuses_the_step
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'docshares')
E   AssertionError: assert ('refused', '..., 'docshares') == ('refused', '..., 'docshares')
E     
E     At index 1 diff: 'voc_eval3_wrong_reason' != 'unregistered_link'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py::test_a_link_default_s_delete_could_not_reach_refuses_the_step[True-a-link-the-registry-does-not-hold]
========================= 2 failed, 37 passed in 7.37s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.16s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.96s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_review_links.py .      [100%]

============================== 1 passed in 1.01s ===============================
```

## Reasons

`test_a_link_default_s_delete_could_not_reach_refuses_the_step`: as its name says. This case: `True-a-link-the-registry-does-not-hold`. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's rebuilt commit and its carries (voc-eval3's lines in voc-lead.md, 12-06 14:35 to 12-07 06:59) and run again here.
