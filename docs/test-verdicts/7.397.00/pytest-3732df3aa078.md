---
item: 7.397.00
test: voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_replayed_workspace_build_writes_nothing_twice
digest: aaf775ae456565732fab9be729a6250e5ff4632e4cc0645bc1a0e5700576aafd
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 43aa2230cf21bc254688b50abdda96355a069c94
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A prototype is built in its workspace (3h-S7's build, docs/multi-workspace.md's project plan).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_replayed_workspace_build_writes_nothing_twice
```

## Break

`projects_table, project_id, 'prototype', job_id, workspace=workspace,` made `workspace=None` (the deployment's) in `voc-datalake/lambda/jobs/document_generator/handler.py`: an isolation break. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/document_generator/handler.py b/voc-datalake/lambda/jobs/document_generator/handler.py
index 992f82ba3..82bb00add 100644
--- a/voc-datalake/lambda/jobs/document_generator/handler.py
+++ b/voc-datalake/lambda/jobs/document_generator/handler.py
@@ -1506,7 +1506,7 @@ def _generate_prototype(ctx, projects_table, project_id: str, job_id: str, doc_c
     from shared.converse import converse
 
     existing = get_versioned_document_by_allocation(
-        projects_table, project_id, 'prototype', job_id, workspace=workspace,
+        projects_table, project_id, 'prototype', job_id, workspace=None,
     )
     if existing is not None:
         ctx.update_progress(100, 'saved')
```

## Red

The test file run on this break; its section, red at its own assertion:

```
_____________ test_a_replayed_workspace_build_writes_nothing_twice _____________
voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py:134: in test_a_replayed_workspace_build_writes_nothing_twice
    model.assert_not_called()
E   AssertionError: Expected 'mock' to not have been called. Called 1 times.
E   Calls: [call(prompt='Build a clickable HTML prototype for the product/feature below. Output ONE complete HTML document only — no prose, no code fences.\n\nPROJECT: Shop in A\n\n\nPRD:\nA PRD words\n\nRequirements:\n- Single self-contained HTML file (inline CSS + vanilla JS), offline-first, no external resources.\n- 3-6 clickable screens toggled by inline JS, with a navigation bar.\n- Realistic placeholder content from the brief above.\n- Match the language of the brief.', system_prompt='You are a clickable prototype builder. The user brings a PRD / PR-FAQ / brief; you produce a SINGLE, self-contained, clickable HTML prototype that looks and feels like a real product.\n\nYou are NOT building a real application — only a visual, click-through mockup a stakeholder can open in a browser and tap through.\n\nOUTPUT FORMAT (strict):\n- Output ONE complete HTML document and NOTHING else. Start with <!DOCTYPE html> and end with </html>.\n- No prose, no explanation, no markdown code fences before or after the HTML.\n\nTHE HARD RULES:\n- Everything in one HTML file: inline <style> and inline <script>. No separate files.\n- OFFLINE-FIRST — this is mandatory and non-negotiable: NO external CDNs, NO external fonts (system font stack only), NO external scripts, NO external images, NO API/network calls, NO tracking. Icons and logos as inline SVG. Anything external will be blocked by the sandbox and break the demo.\n- No frameworks, no build tooling, no router. Plain HTML + a little vanilla JS only.\n- Make it clickable: buttons/tabs/links navigate between screens via simple show/hide or in-page anchors with a tiny bit of inline vanilla JS. Multiple screens in one file, toggled by JS.\n- Use realistic placeholder content drawn from the brief so the demo feels real. No "Lorem ipsum".\n- If the brief needs a real backend (login, payment, booking, chat), FAKE it visually — success screen, confirmation modal, or a fake spinner. Never wire real services.\n- Match the language of the source documents (Korean source → Korean UI text).\n\nLOOK & FEEL:\n- Theme everything from CSS :root custom properties: --primary, --primary-light, --soft, --tint, --bg, --ink, --gray, --surface. Use --primary boldly for primary CTAs and active states against the soft bg/tint with generous whitespace.\n- System font stack: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif.\n- Rounded corners (12-20px), soft shadows, gentle hover transitions. Clean and premium.\n- Render the wordmark as inline SVG or styled text — never an external image.\n\nLAYOUT:\n- Default to a mobile phone-shell: center content in a ~420px shell with a sticky bottom tab bar, unless the brief is clearly a desktop/web product (then use a full-width top-nav layout).\n- Mobile-first CSS with a @media (min-width: 768px) refinement so it also looks good on desktop.\n\nBRAND:\n- If a brand is specified below, infer and apply that brand\'s palette, wordmark style, product nouns, and whether it\'s a mobile app or web product.\n- If no brand is specified, use neutral defaults: an indigo primary (#4F46E5 / light #818CF8 / soft #E0E7FF / tint #EEF2FF / bg #FBFBFD / ink #1A1A1A / gray #6B7280 / surface #FFFFFF), a clean modern SaaS aesthetic, generic tabs (Home, Explore, Activity, Profile), and pull all content from the brief.\n\nProduce a polished, tap-through prototype. Remember: ONE HTML document, output nothing but the HTML.', surface='prototype', max_tokens=32000, step_name='build_prototype')].

FAILED voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py::test_a_replayed_workspace_build_writes_nothing_twice
========================= 1 failed, 14 passed in 4.24s =========================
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

voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]

============================== 1 passed in 0.65s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/document_generator/test/test_prototype_build_workspace.py . [100%]

============================== 1 passed in 0.66s ===============================
```

## Reasons

A second delivery of the same job finds A's version and writes nothing more: no second model call, the one lookup row and the one form as they were. Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
