---
item: 7.406.00
change: exemption all no-behaviour 35dd185bc720
proposed_by: voc-mp-e/main-merge
reviewer: voc-eval/mp-e-merge-r1
sha: 0bbf9c489857c76a391c256072ac561b4c1b5de6
tree: 412b790f4df973e9ffae01b5c2ab1b88c8689f14
---

## Reasons

The change behaves as before: dependency updates (npm, Actions; lockfiles regenerated, npm audit fixes), Zod 4's
`error` option for the deprecated `message` on the same refinements and texts, CSS `breakInside`,
prototype-walkthrough.ts's step fields as their own record (the same JSON schema), Python annotation and test-variable
renames, docs, the CodeQL acceptance and the version. No route, handler, stack resource, UI flow or stored data
changes. Its checks: tsc (CDK app, frontend app and specs, stream), eslint, the vitest suites (CDK app, frontend,
stream), pytest and the audits in validate.sh, and scripts/dependency-overrides.test.mjs for the two new overrides.

Agreed. The reason's hash is the registry's (35dd185bc720), and the item is no-behaviour by the decision record
beside this one, which I reviewed on the same diff: the staged change against 0bbf9c489 (lockfiles excluded) holds
only Zod `message` to `error` with the same texts and predicates, the same walkthrough JSON schema split into a const,
`breakInside` for its legacy alias (already `avoid` on every `[data-pdf-section]` through the print stylesheet),
annotation-only Python under `from __future__ import annotations`, test-variable renames and one more JWT case,
dependency, override, Actions, CodeQL, docs and version changes. No layer has a behaviour to prove, so `all` holds.
