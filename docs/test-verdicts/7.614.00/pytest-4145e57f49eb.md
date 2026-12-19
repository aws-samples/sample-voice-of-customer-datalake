---
item: 7.614.00
test: voc-datalake/lambda/api/test/test_chat_workspace.py::test_a_platform_admin_reading_a_deleted_or_unknown_workspace_gets_the_one_404[made-up]
digest: cd9532689dba5bb35904f208d3665d57b2a171ff2e1774dae42450aa83d1df2d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_chat_workspace.py::test_a_platform_admin_reading_a_deleted_or_unknown_workspace_gets_the_one_404[made-up]'
```



## Break

A platform admin's chat list in a deleted or unknown workspace answers empty, not the one 404.

```diff
diff --git a/voc-datalake/lambda/api/chat_handler.py b/voc-datalake/lambda/api/chat_handler.py
--- a/voc-datalake/lambda/api/chat_handler.py
+++ b/voc-datalake/lambda/api/chat_handler.py
@@ -229,8 +229,7 @@
     except WorkspaceNotFoundError:
         event = app.current_event.raw_event
         named = (request_header(event, WORKSPACE_HEADER) or '').strip()
-        if is_workspace_id(named) and not is_synthetic_subject(get_caller_subject(event)) and is_platform_admin(event) \
-                and is_live_workspace(named, FAILED_WORKSPACE):
+        if is_workspace_id(named) and not is_synthetic_subject(get_caller_subject(event)) and is_platform_admin(event):  # voc-eval break
             return None
         raise
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py F                    [100%]
voc-datalake/lambda/api/test/test_chat_workspace.py:337: in test_a_platform_admin_reading_a_deleted_or_unknown_workspace_gets_the_one_404
E   AssertionError: assert (200, {'conversations': []}) == (404, {'succe...e not found'})
E     
E     At index 0 diff: 200 != 404
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_chat_workspace.py::test_a_platform_admin_reading_a_deleted_or_unknown_workspace_gets_the_one_404[made-up]
========================= 1 failed, 1 warning in 0.71s =========================
```

## Green

After `chat_handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.69s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_chat_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.67s =========================
```

## Reasons

- **Tests the item.** A platform admin reading a deleted or unknown workspace gets the one 404.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a platform admin's chat list in a deleted or unknown workspace answers empty, not the one 404), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO).
- Recorded by voc-eval/248 on voc-lead's 7.614.00 first commit (227b080bb, voc-mp-d's ten among it). The break is the one this test was pre-judged on (GO). Recorded again at 83d086ada with voc-mp-d's 3a7aede7a and b94df5d6a in the tree (the e2e's shared signInAsMockCaller and the jscpd helpers moved its digest; both test-only, pre-judged GO): the same break.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
