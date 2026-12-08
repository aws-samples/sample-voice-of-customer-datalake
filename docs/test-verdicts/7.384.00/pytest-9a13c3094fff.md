---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_design_tool_tokens_are_the_settings_routes
digest: 4ce0517b2b4e7e09db84f061afb5d3b4cf448a493596426e62f2ce8fe76a95e0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's plugins step, the last of the review notes of 7.366.00 and 7.367.00: the shared secret's keys are given to their plugins over every plugin the checkout has, so a plugin the deployment's ceili…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_design_tool_tokens_are_the_settings_routes
```

## Break

In `scripts/workspaces/migrate_copy.py`, `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)` made `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)[:1]`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -795,7 +795,7 @@
 DESIGN_TOOLS: Final = 'design-tools'
 #: The tokens the design integrations secret holds (lib/stacks/core-cdn.ts; shared/design_references.py reads them):
 #: the settings route's list (shared/workspace_credentials.py ``DESIGN_TOOLS_TOKENS``).
-DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)
+DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)[:1]
 WOULD_COPY_DESIGN_TOOLS: Final = 'would_copy_design_tools'
 DESIGN_TOOLS_COPIED: Final = 'design_tools_copied'
 #: Default already holds tokens that are not the deployment's: left as they are, the step stops.
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:100: in test_the_design_tool_tokens_are_the_settings_routes
E   AssertionError: assert ('figma_token...github_token') == ('figma_token',)
E     
E     Left contains one more item: 'github_token'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_the_design_tool_tokens_are_the_settings_routes
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: test the design tool tokens are the settings routes. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)` made `DESIGN_TOKEN_KEYS: Final = tuple(DESIGN_TOOLS_TOKENS)[:1]`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.384.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
