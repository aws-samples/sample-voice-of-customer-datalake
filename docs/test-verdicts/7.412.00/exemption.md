---
item: 7.412.00
change: exemption e2e no-user-flow 07af39d52327
proposed_by: voc-lead/t18
reviewer: voc-eval3/1
sha: a2c912d0554c7f5fe37f77345fa5c3a9979cb2fa
tree: 80f07eda920e787a1b18f19533501e48bfb1c330
---

## Reasons

Agreed. The reason's digest is 07af39d52327. Read against its commit and the train's tip: it changes one route's check, shared/library_routes.py `_check_project`, behind the projects' switch (`PROJECTS_RESOLVE`), off in every deployment. With the switch off the route answers as before (a workspace's link refused by name, now with its code `project_link_unavailable`), and the Library page offers no project field in a workspace, so no flow a person can drive changes. The flow the switch opens (a workspace's own project linked; the 409 outside a workspace) is driven through the page by 7.414.00's e2e. The route's rules are pinned by 7.412.00's seven unit tests, each red on its own break at this sha (the switch on and off, the membership, the scope, the empty id, the level check, create and edit).
