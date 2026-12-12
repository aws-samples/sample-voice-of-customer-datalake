---
item: 7.572.00
change: exemption all no-behaviour 2fe581ed5f76
proposed_by: voc-mp-e/m3
reviewer: voc-eval/248
sha: b9d92a780
tree: ed61c83016b772862198cd7fb51afa997b4d374f
---

## Reasons

Agreed. The reason's digest is 2fe581ed5f76. 7.572.00 (0040301a7) changes only the roadmap gate's own program
(scripts/feature_gate/resolve.py, jsscan.py, cli.py, checks.py), its tests (scripts/feature_gate/test/) and its records,
and the version line in the package files; no product file under voc-datalake changes, so no page, route or answer a
person meets changes. I am the evaluator who judges by this gate, so I reviewed its change rather than relying on it:

- **The evidence rule is unchanged.** A vitest verdict still needs exactly 1 passed, 0 failed and the test's own title
  on a passing line (verdict.py); a case is registered and judged by its filled title, which vitest prints as written.
- **A case resolves to its template only when exactly one template fills to it** (`resolve._named`, `_template_path`);
  a title written out is taken first; two templates of one level that fill a name refuse it.
- **One entry per test:** a template's cases share its `test_key`, so a second case of one template is refused at
  register and named by check, as for a pytest node's cases. A bare template is refused at register and at accept,
  naming the `vitest list --no-static-parse` command that lists its cases.
- **Its tests:** `scripts/feature_gate/test/` passes whole on this tree; `test_each_cases.py` (16 tests) covers each of
  the points above. Its proposer measured each red on a cut of the change; I read the change and ran the suite, and did
  not repeat the cuts.

Its `feature -> no-behaviour` decision is reviewed too. Judged at b9d92a780.
