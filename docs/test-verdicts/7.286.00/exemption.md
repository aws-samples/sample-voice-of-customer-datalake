---
item: 7.286.00
change: exemption e2e no-user-flow 1e09b2a35522
proposed_by: voc-mp-d/author
reviewer: voc-eval/207
sha: 44ba4ee03
tree: 1b965fca2cbe91ef7b3ca094ae5a834cdb12c5ba
---

## Reasons

Agreed. The reason's digest is 1e09b2a35522. The item is an operator script (scripts/workspaces/migrate_default.py)
run with the operator's own credentials, as S0's switch_projects.py is: never a route or a page, so no person's flow
reaches it in a browser, and it changes nothing. Its path end to end is pinned by its own tests, each red at its own
assertion on its rule's break:
- `main` over moto tables, S0's check driven to its write step as a dry run: red with `apply=True`, exit 2;
- the handler's NOT_YET read in an operator's shell with no environment;
- ready only when every check passed and none is left unbuilt;
- the refusal of today's unbuilt preconditions, each named;
- a dirty checkout's code checks not judged;
- the switched deployment's gap walk;
- an S0 AWS error kept as the error status;
- a missing failure queue refused;
- the declared blockers held to their code;
- S0's gap check alone.
