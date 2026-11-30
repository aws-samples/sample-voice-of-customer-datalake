---
item: 7.192.00
change: kind feature -> fix
proposed_by: voc-mp-e/author
reviewer: voc-eval/98
sha: 250599190
tree: eff44e6bbd45ef2ef3570322aca76c6d5d86fc5d
---

## Reasons

Two bugs fixed, each found as a flaky test: the comment rail missed a content change made between its first measure and the start of its watch (useCommentLayout), and a voice session's end-grace and release timers were never cleared (voiceConnection). Each has a regression test red before its fix. The third change is test-only (DocumentSurface's spec preloads the editor's chunk).

Reviewed again on the carry onto 7.191.00 (250599190): the staged web-app and test changes are 69e565ac0's line for line, only the item renumbered. The two product changes stay in the browser: useCommentLayout schedules one more measure after its watch starts, and voiceConnection keeps its two timers and clears them on finish, on a new end and on connect. No route, field, write or resource is added. So the first review holds.
