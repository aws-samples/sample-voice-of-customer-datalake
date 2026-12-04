---
item: 7.292.00
change: kind feature -> fix
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/217
sha: 8d7e16989
tree: a1a3348c7d7106f7db0a7d06aac08c516d97dd14
---

## Reasons

An integrity fix to shipped code, nothing new a person uses: anyone signed in could add addresses to another's participant list (which its owner then emails), link it to a project, or rename it. Now, for anyone but a deployment administrator, a members add, a list's edit, the people POST's list_ids and a project link's list_ids take only lists the caller made; another's answers 404 List not found, as an unknown id, and nothing is written. Pinned by the registered test, red at its own assertion on each route's check dropped.

Agreed. It repairs a gap in shipped participants code that let any signed-in user change what another's list holds and which project it is linked to, the integrity side of the email probes; no page or flow is new, and an administrator's answers are unchanged. The registered test is red at its own assertion on each of the rule's breaks: the ownership check answering nothing, the members add's and the list's edit's own calls dropped, `own_lists`' check dropped (the people POST's and a project link's `list_ids`), and the check's `any` made `all` (one of theirs beside one of the caller's own). 7.235.00's list-edit test also pins another's 404.
