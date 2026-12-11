---
item: 7.322.00
test: voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py::TestAWorkspacesGithubSvgLogo::test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
digest: 630c97a6c12e56edb43a24019b2ac6b41bf57839060d9f2b9466956092371c89
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-i/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Company context per workspace, part 2b, its third slice, behind the projects' switch (`RESOLVE`): a workspace's website
references and its repository references' logo render, read, stored and recorded by voc-design-capture in the
workspace the event names.
- A workspace's website reference is added and refreshed there (nothing of the design system is refused in a
  workspace any more): its capture's event names the request's workspace (`workspace_payload`, from the resolved
  membership).
- The capture reads the reference in that scope only (another scope's id reads as none, and the event is skipped),
  stores its logo preview and icons under the workspace's `ws/{ws}/company-context/design/`, and records the outcome
  on the workspace's row. The repository logo's render event names the scope too, and the render reads, stores and
  writes there.
- A design worker's Bedrock calls and log lines are counted to the event's scope (`attributed_event_scope`; a
  malformed field: to no one).
- The capture role may put one workspace id's `logo_preview_*` and `icons_*`, and read and update its design-system
  partition (`StringLike`, one id in the pattern).
- With the switch off, the deployment's references, as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py::TestAWorkspacesGithubSvgLogo::test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
```

Every run below is this command, run from the root of a scratch tree checked out at c92ac348a (the author's committed
tree, nothing unstaged). `-c`, `--rootdir` and the node id point into that tree (`<scratch>`), and `-rA` was added to
show the passing line. Interpreter: CPython 3.15.2. The author's tree was not edited.

## Break

The render stores a workspace's drawn logo under the deployment's prefix. In the scratch tree:

```diff
diff --git a/voc-datalake/lambda/design_capture/logo_job.py b/voc-datalake/lambda/design_capture/logo_job.py
index 2a01fdeb9..5f9a8e346 100644
--- a/voc-datalake/lambda/design_capture/logo_job.py
+++ b/voc-datalake/lambda/design_capture/logo_job.py
@@ -141,7 +141,7 @@ def run_logo_render(event: dict, table: Any, kit: BrowserKit, s3: Any, bucket: s
         return {'status': 'skipped'}
     drawn = _draw(kit, request.logo, fetch)
     stored = (design_logo.store_rendered(request.logo.source_url, drawn[0], request.ref_id, s3, bucket, drawn[1],
-                                         workspace=request.workspace)
+                                         workspace=None)
               if drawn else None)
     if stored is not None:
         written = _write(table, request, 'logo', stored)
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ TestAWorkspacesGithubSvgLogo.test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment _
voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py:186: in test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
    assert own['extracted_design']['logo']['preview_key'] == (
E   AssertionError: assert 'company-cont...3456789ab.png' == 'ws/ws_01JC3Q...3456789ab.png'
E     
E     - ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/company-context/design/logo_preview_ref_0123456789ab.png
E     ? ---------------------------------
E     + company-context/design/logo_preview_ref_0123456789ab.png
----------------------------- Captured stdout call -----------------------------
{"level":"INFO","location":"_render_once:339","message":"SVG logo rendered","timestamp":"2026-12-11 12:00:00,427+0000","service":"test-voc","bytes":274,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
{"level":"INFO","location":"run_logo_render:153","message":"Logo render finished","timestamp":"2026-12-11 12:00:00,435+0000","service":"test-voc","status":"rendered","ref_id":"ref_0123456789ab","written":true,"workspace_id":"ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8"}
------------------------------ Captured log call -------------------------------
INFO     test-voc:logo_render.py:339 SVG logo rendered
INFO     test-voc:logo_job.py:153 Logo render finished
=========================== short test summary info ============================
FAILED voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py::TestAWorkspacesGithubSvgLogo::test_it_is_drawn_and_recorded_in_the_workspace_never_the_deployment
============================== 1 failed in 0.53s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py .  [100%]

============================== 1 passed in 0.48s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py .  [100%]

============================== 1 passed in 0.49s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/design_capture/test_inline_and_github_svg_logo.py .  [100%]

============================== 1 passed in 0.48s ===============================
```

## Reasons

- **tests_item**: a render event naming W, with the same reference id in W and in the deployment, draws and records the logo on W's row (its preview under `ws/{W}/company-context/design/`), leaves the deployment's row without a logo, and writes every object under `ws/{W}/`.
- **real_path**: voc-design-capture's own `logo_job.run_logo_render` on a real `render_event` (a fake browser kit that answers the drawn PNG; the settings table and the raw bucket in moto), so its own read, store and row update run in the scope the event names.
- **fails_on_break**: with the break above, the test is red at its own assertion (Red).
- **not_tautology**: the expected statuses, keys and prefixes are the test's literals or rows and objects read back from moto, not values the worker computed.
- **stable_3x**: three green runs, each alone. No clock, sleep or network is involved (moto and fakes, in process).
- **runs_in_gate**: a `test_` method of a `Test` class in `lambda/design_capture/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval3/1: on train 4 (4346cfeed): 7.341.00 (voc-mp-i's follow-ups 2) changed this test's file (its cases, helpers and two fixed tests), so its digest moved; its assertions are unchanged. 7.341.00 rewrote the code around the recorded break, so the same change was made again on today's code; the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
