---
item: 7.574.00
change: exemption e2e live-only 4fb12eeefb1b
proposed_by: voc-mp-e/m3
reviewer: voc-eval2/1
sha: b9d92a780
tree: 045d780aac5427655dd56c08b290cf6c5fd4979c
---

## Reasons

Agreed. The reason's digest is 4fb12eeefb1b. What changes is the route split's slice D: once the cut-over's mark exists,
the chat stream answers a run naming no workspace the 409 `workspace_required`, its moved sentences point to default,
the agents calls of the stream and of the plan step name the workspace, and a deployment token's MCP call is refused.
All of that is the stream Lambda's, the plan step's and the global MCP endpoint's own code, which only a deployed stack
runs: the dev mock answers `POST /chat/stream` with its own stand-in (`handleAssistantStream`), not the stream Lambda,
and serves no plan step or MCP endpoint. One precision on the reason's wording: the dev mock does have a move switch
(mock-workspaces.js `moved: true`, slice E's e2e), but it drives only the web app's reads and the mock's own agents
routes, never slice D's code, so no browser flow reaches D's rules before a real cut-over writes the mark. So the e2e
layer is live-only: M3's rehearsal on a staged stack is its live check. Below the browser, its 39
registered tests drive the stream's, the plan step's and the MCP endpoint's own rules, each judged on a break of its
rule at this train. As for slices A and B (7.566.00, 7.567.00), the layer stays open until that live verdict is recorded
or the owner approves a gap for it.

Judged on voc-lead's train 55 at b9d92a780 (tree 045d780aa, the slice D fix staged), in a scratch tree made equal to it.
