---
item: 7.558.00
change: exemption e2e no-user-flow 032f7a759f03
proposed_by: voc-mp-h
reviewer: voc-eval2/1
sha: 6e6183324
tree: efe02c9095a2b9b3449a425d4e8d76243543cb97
---

## Reasons

Agreed. The reason's digest is 032f7a759f03. 7.558.00 is a project's delete also removes its participant links (and the project from each list's and person's `project_ids`), with an operator backfill script. A deleted project already answers 404 on every route, its participants view included, so the links it no longer keeps were already unreachable to a person: no page, no route a browser calls and no answer a person reads changes. Below the browser, its 32 registered tests drive its own
code (on moto, or the synthesized stack), each red at its own assertion on a break of its rule, restored byte for byte,
then green 3x.

Judged on voc-lead's train 48 at 6e6183324 with its landing fix staged (tree efe02c909), in a scratch tree made equal to
that tree.
