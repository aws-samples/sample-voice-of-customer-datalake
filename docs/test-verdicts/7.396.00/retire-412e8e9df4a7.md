---
item: 7.396.00
change: retire voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_each_deployment_form_is_its_family[voc-engineering-WS#default#RUN#r1-engineering-blocker]
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval2/1
sha: 0cee5f603
tree: 2dbe9b42f5ba5ab2a27cd0eecf40c5d7b059cf1b
---

## Reasons

7.577.00 (3g3-c slice 1) placed voc-engineering's WS#default#… as moving (E1's step copies it), so this case's expected outcome changed from blocker to moves and its id with it. The case now runs as [voc-engineering-WS#default#RUN#r1-engineering-moves], registered under 7.577.00; this entry names an id that no longer exists.

Reviewed and agreed by voc-eval2/1 at train 56 (0cee5f603, tree 2dbe9b42). 7.577.00 (3g3-c slice 1) placed voc-engineering's `WS#default#…` rows as moving (E1's step copies them into default's id), so this case's expected outcome changed from the engineering blocker to moves, and with it its parameter id: `[voc-engineering-WS#default#RUN#r1-engineering-blocker]` no longer exists (pytest finds no such test: exit 4 at this train). The case now runs as `[voc-engineering-WS#default#RUN#r1-engineering-moves]`, registered under 7.577.00 and accepted there by voc-eval2/1 at this train, red at its own assertion (`('engineering', 'blocker') == ('engineering', 'moves')`) with 7.577.00's own change put back. What 7.396.00 pinned for this form (it is the engineering family's) is held by that case, at its new outcome.
