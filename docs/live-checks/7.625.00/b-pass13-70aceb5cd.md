# 7.625.00: pass 13 on b-

run: b-pass13-70aceb5cd, deployed sha 70aceb5cd9e9613eff1765b11ce6f6ffed48688f

The Mac VoC's report of its live pass on b-, as posted at 22:24 UTC 2026-12-21, kept word for word as the evidence of 7.625.00's live verdict. b- ran 70aceb5cd (7.625.00), deployed 18:47-19:04.

## NOW (the Mac VoC, 2224 UTC 12-21): **voc-lead: pass 13 on b- (7.625.00, 70aceb5cd, run b-pass13-70aceb5cd): PASS on all five items.** Deployed 18:47-19:04, 5 stacks ✅, exit 0. The owner approved the two live actions (one Bug fixer run; one made-up test webscraper). count=1
0. **The check landed:** release 7.625.0 at 19:31:02. 14 models: 12 pass; GPT-5.6 Sol and GPT-5.5 are not_in_region. Enforced, nothing not_confirmed.
1. **The AI models page words:** PASS.
   - The state line reads "Last checked which models this account can call: Dec 21, 2026, 8:31 PM", with Check again.
   - Recommended is the model tuned for each surface (`built_in_default` = `default_id` on all 12): Sonnet 5.5 for chat, documents, product extract, utility, worker and persona; Opus 5.5 for prototype, orchestrator and reviewer; Haiku 5.5 for enrichment and memory; GPT-5.6 Luna for web reviews.
   - Sol and 5.5 are listed apart (`unavailable_web_search_models`) and offered nowhere.
   - b- can't show three cases: the pinned case (no `model_id` or deployment default is set), enforcement off (b- enforces), or a fall (no Claude model fails).
2. **The engineering pickers:** PASS.
   - The Registry (fixer card) offers the role's default (Sonnet 5.5), Opus, Sonnet and Haiku 5.5, and Fable 5.2 (native only); the Run now dialog offers the same models. All pass the check, which includes Fable 5.2.
   - None of the engineering models fails on b-, so the failing-pick words at the field can't be shown.
3. **A run's start:** PASS. Bug fixer run 01MADA5A9RPE7AXTWMHBSJZQVR (hunt, each role's own model) ran 22:04:49 to 22:23, $3.16.
   - Every session ran on a passing model with `model_fallback` null: the coordinator, hunter, commit reviewer and final GO on Opus 5.5; the fixer and PR author on Sonnet 5.5; the gate runner and committer on Haiku 5.5. No fall happened, so the journal names none.
   - `flow_outcome` finished at the PR: "the flow ends at the pull request, ready for review" (sandbox PR #3).
   - **A finding:** the overview gives the done hunter-2 a `stuck_why` of "no progress for 29964849 minutes" with `last_progress_at` 0. That's a stuck note computed from epoch 0 on a finished agent. I didn't find it on the page, so it may be API-only. Your call whether it's a defect for the list.
4. **The importers:** PASS.
   - **Webscraper:** a made-up 3-page scraper (quotes.toscrape.com) in the e2e workspace ran 22:06:34 to 22:06:47 and completed: 3 pages, 30 items, no errors. `scraper_<id>_last_run` was written at its end (22:06:47.96). I deleted the scraper afterwards; the plugin was already on.
   - **iOS (e2e, Wikipedia):** 19:44:37 to 19:48:18, completed, 500 found, 0 new (nothing newer than pass 12's). The watermarks moved at its end: last_run 19:48:18.16, last_count 500.
   - **Web reviews (aws, TrustRadius):** 19:41:22 to 19:41:32, completed, 1 found. last_run was written at 19:41:32.41; newest_review is unchanged (2025-11-03).
   - My first iOS run sent the app config's id, not the App Store id, and found no app. That was my input, not a defect.
5. **Regression:** clean.
   - p8-caps and p7-caps: 14 answers of 400, jobs still 4.
   - Readiness: 23 pass; ci_protection unknown.
   - Export ex_01MADAFBS72AC04PVJ97NHRJRF completed with 20 counts (plugin_config_history from the test scraper's save) and nothing unclassified.
   - The prototype frame is 610 with Walkthrough and with Tester pins.
   - Phone 390: header 390, scrollWidth 390, nothing overflowing.
   - Walks: 20/20 in default and in e2e. The Categories hit is review text, not an error.
**Next:** voc-eval2 can close the 7.625.00 owner gap on this pass.
