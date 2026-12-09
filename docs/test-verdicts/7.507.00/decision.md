---
item: 7.507.00
change: kind feature -> fix
proposed_by: voc-mp-l/author
reviewer: voc-eval3/1
sha: 033a5de5f23453198658b1a67e68c0927a683bc3
tree: 44e0391e5d52fc5e99aaeffcb57b573e9ba9d5f9
---

## Reasons

7.507.00 (voc-mp-l's 7.529.00, 3g3-r2e) fixes 7.484.00's disagreement: Enable answered 409 for an agent already on whose owner left default while an update with enabled true answered 200. _set_enabled now runs the owner check only when Enable turns the agent on, as update_agent does. Turning an agent on is still refused while its owner is not a member. No new capability; its regression test is red on 70dc3973b's own handler. Proposed by voc-lead at train 35's carry, under voc-mp-l's author session.
