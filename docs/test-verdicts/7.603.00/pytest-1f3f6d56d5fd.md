---
item: 7.603.00
test: voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_replacing_a_frozen_grant_refuses_with_the_freezes_503[the-marked-workspaces]
digest: cd42b8e66825a6f48c6cb5db508e33b14a35188b046cc9ed82d35bbdd9f1a391
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: 46489e50f
tree: 2f0adac58e26357d6b5ea53988a193ba3ce8f14c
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_replacing_a_frozen_grant_refuses_with_the_freezes_503[the-marked-workspaces]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 62's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dd2bfd2a0.

## Break

The consent no longer reads, under the freeze, the grant it would replace.

```diff
diff --git a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
--- a/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
+++ b/voc-datalake/lambda/shared/mcp_oauth_consent_routes.py
@@ -161,7 +161,7 @@
     scope = _consented_scope(body, request)
     # The pin is checked in the workspace the sign-in is approved in (shared/mcp_workspace_pin.py ``require_pin``).
     project_id = require_pin(_projects(), body.get('project_id'), caller, context, public_error=FAILED_CONSENT)
-    checked = _refuse_replacing_a_frozen_grant(grants.grant_id(caller.subject, request.client_id))
+    checked = None  # voc-eval break
     now = _now()
     if not store.put_grant(_projects(), grants.grant_item(
             subject=caller.subject, username=caller.username, is_admin=caller.is_admin, client_id=request.client_id,
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py F            [100%]
voc-datalake/lambda/api/test/test_freeze_consent_replace.py:76: in test_under_the_freeze_a_consent_replacing_a_frozen_grant_refuses_with_the_freezes_503
E   AssertionError: assert (200, {'redir...method=S256'}) == (503, {'succe...y_after': 60})
E     
E     At index 0 diff: 200 != 503
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_freeze_consent_replace.py::test_under_the_freeze_a_consent_replacing_a_frozen_grant_refuses_with_the_freezes_503[the-marked-workspaces]
========================= 1 failed, 1 warning in 0.82s =========================
```

## Green

After `mcp_oauth_consent_routes.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.82s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_freeze_consent_replace.py .            [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

## Reasons

- **Tests the item.** Under the freeze a consent replacing a frozen grant refuses with the freezes 503.
- **Real path.** Drives the real consent route and its freeze middleware (POST /connect/oauth/consent) on moto, the grant store and the freeze's own state.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the consent never checks the grant it replaces), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 62 as 7.603.00 (at dd2bfd2a0, tree 25d6973d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's 7.610.00 carry (at 46489e50f, tree 2f0adac5): 7.610.00 edited this test's file or a module it reads, which moved its digest, and rewrote the line the earlier Break was on. So the Break above is the earlier verdict's rule written again on today's line, the same product rule broken the same way; the Red and Green are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
