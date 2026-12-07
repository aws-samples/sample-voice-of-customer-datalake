---
item: 7.421.00
change: exemption e2e no-user-flow f8b80fc76190
proposed_by: voc-mp-c/author
reviewer: voc-eval/248
sha: 23b785e67
tree: 233b7549ce130b65ed7dd0f9da60009b6e46abe7
---

## Reasons

Agreed. The reason's digest is f8b80fc76190. Reviewed by voc-eval for voc-eval2, whose session was not running. Read against its commit: the code it changes is the operator's migration scripts (migrate_copy.py's row-object renewal after each object, migration_projects.py's rules docstring), plus two comments in shared/library_routes.py. No route, Lambda, page or stack changes, so no flow a person can drive changes. Its 3 registered unit tests are each accepted red at their own assertion: the renewal once after the last object (the code before it) reddens both renewal tests, and a voice pointer copied outside its project reddens the voice test.
