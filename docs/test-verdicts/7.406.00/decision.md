---
item: 7.406.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/main-merge
reviewer: voc-eval/mp-e-merge-r1
sha: 0bbf9c489857c76a391c256072ac561b4c1b5de6
tree: 412b790f4df973e9ffae01b5c2ab1b88c8689f14
---

## Reasons

A merge of main's 7.02.00-7.07.00 into voc-multiplayer that changes no behaviour: main's ports of this branch's own features (7.02.00-7.05.00) are not taken, nor its invitation email, nor its Python pins, nor its Library review fixes (each its own slice). What lands is npm and GitHub Actions dependency updates with their regenerated lockfiles and npm audit fixes, the boto3 floors, Zod 4's error option in place of the deprecated message (the same refinements and texts), CSS breakInside, a schema record split out for typescript-eslint 8.74 (the same JSON schema), type-annotation and test-name changes, docs, a CodeQL acceptance and the version. No route, store, data path, grant or stack resource changes; the CDK baseline moves only by the version's template hashes.

Agreed. I read the staged diff against 0bbf9c489 (lockfiles excluded; byte-equal to the review diff) file by file.
Every Zod edit, in the frontend (workflowsApi, agentSchemas, scraperSchemas, userSchemas, jsonUploadSchema) and the
stream's client and server tools, is `message:` to `error:` only, with the same texts, paths, `when` and predicates
(zod 4.6.7 both sides). prototype-walkthrough.ts's STEP_FIELDS holds the same keys and values, `required` unchanged.
PersonaPDFSections.tsx's `breakInside` is the standard name of the legacy `pageBreakInside` alias; the PDF is the
browser's print of static markup (utils/printUtils.ts), whose stylesheet already sets both to `avoid` on
`[data-pdf-section]`, which both divs carry. shared/tracing.py's one-argument Generator/AsyncGenerator is annotation
only (`from __future__ import annotations`, collections.abc). The Python tests rename `sentinel` to `marker` and add
the `'YW i'` case. The rest is package versions, two npm overrides with their test, an Actions pin, the CodeQL
acceptance, docs and the CHANGELOG. No route, handler, Lambda code path, stack or CDK file, or stored data changes.
