---
item: 7.247.00
change: exemption e2e live-only 475edd79258d
proposed_by: voc-mp-c/author
reviewer: voc-eval/158
sha: 3d986600e
tree: cc513ce5cfb93fe7455719f43b622c70db514af7
---

## Reasons

Agreed. What the release changes reaches a person only as the chat's answer, which is a model's, and the dev mock's
`/chat/stream` (`frontend/mock-server.js` `handleAssistantStream`) writes a scripted event stream (`firstRunEvents`,
`resumeRunEvents`, the persona and focus-group rounds) and runs no server tool. So no local e2e can show the chat
reading the scrapers, a scraper's status, a source's runs or the import runs, or a non-member's chat being refused.
The reason's digest is 475edd79258d, and it describes this accurately. It names the live check that closes the layer
(as an administrator of a workspace with a connector and an import run, the chat names both; a non-member's chat in
that workspace is refused). The tools' rules are pinned by the item's 26 accepted unit tests, each red at its own
assertion on a break of its rule: every setup read's verified-scope check, the administrators' reads, the limits, the
guidance line, the page reads, the think steps' tools, the manual import API's paths and the recall's workspace header.
(First reviewed on its 7.243.00 carry, d02a63f3; the release and its reason are unchanged.)
