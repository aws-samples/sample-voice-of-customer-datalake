---
item: 7.112.00
change: kind feature -> fix
proposed_by: voc-p7109-02/author
reviewer: voc-eval/6
sha: ecce2e15e525cb9a9979b95196802600d775a0a2
tree: a3bbc5b2335459ff601460b268423f6663e88b18
---

## Reasons

7.112.00 is a patch: it fixes the review findings deferred from the 7.104.00, 7.105.01 and 7.109.01 gates, with no new feature (CHANGELOG [7.112.00]: Changed, Fixed, Security and Upgrade notes only; the Changed bullets are a docs correction, tests and an internal cache removed). Its fixes: the product source fence's per-prompt random code (S1 / F1 of 7.105.01, a security fix of the existing fence, which also reads past control characters, F3), the extract's schema-less retry held to Bedrock's own refusal wordings (N1 of 7.109.01), a schema-less answer keyed by field (Q1) and a lifecycle state in any case (Q2), the rules naming current_state's states (the 7.105.01 commit review), and a product link's ISO-8859-1 and ASCII read as windows-1252 and an EBCDIC meta charset refused (Q3); with corrections to 7.109.01's notes (D1 and the fence's wording) and the whole-file archives list in docs/source-policies.md. Each fix carries its regression test; the seven registered here prove the fence on the extract's prompt and the PRD / PR-FAQ block, the narrowed retry, the keyed answer, the state's case and the two charset rules.
