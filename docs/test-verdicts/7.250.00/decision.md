---
item: 7.250.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/161
sha: bc32924cd
tree: 226e963e0158d6e9a0e44c4aad44ec4f19647f0c
---

## Reasons

7.240.00's two live gaps, found by the Mac on b- (04:50): in a workspace other than default before the flip, the new-project dialog let a project be typed and said nothing until the server refused it, and its Public said the workspace where it means the deployment. The fix makes the dialog say so as it opens and keep Create off (one hook shared with the Agents dialog), and says Public truly there. No flow, route or write is added. Its regression tests are Projects.test.tsx's, red before the fix; the release also carries the four refused routes' own test functions and a mock e2e of Promote's refusal (7.240.00's follow-ups).

Agreed. Both are wrong results seen live (the Mac on b-): a dialog that offered Create for a write the server refuses, and a Public hint that named the wrong audience. The release makes the dialog say why and keep Create off, and the hint say the deployment; it adds no flow or write. Its regression tests are accepted, each red at its own assertion on a one-rule break: Create offered, no reason said, the pending answer offering Create, an unreadable check silent, Public's deployment hint dropped and shown outside a workspace. Also accepted: the four routes' refusals, the mock e2e of Promote (red when the panel shows no error), and 7.240.00's three follow-ups.
