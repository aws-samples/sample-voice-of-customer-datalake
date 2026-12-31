# The morning brief

Home (`/`) is each user's own morning brief: a greeting, three metric tiles, the brief's cards,
"Things to do", the setup checklist and "How it works". The brief's settings live on
**Account → Morning brief** (`/account/briefing`), with every other personal preference
([Account or Administration](account-vs-admin.md)). The brief is
**off until the user subscribes or presses Refresh**. Nobody subscribed and nobody pressing
Refresh means no model call and no build. Inside a workspace (every request that names one in `X-Workspace-Id`,
every page of a deployment born on workspaces) the brief is that workspace's own: its reviews, counters, categories,
Radar, company memory, agents and projects, built only for a current member of an active workspace
([In a workspace](#in-a-workspace)). A request that names no workspace keeps the deployment's brief, as before. The
15-minute dispatch also reads two rows of voc-workspaces, the migration's freeze and the cut-over mark
([Quiescence](multi-workspace.md#quiescence)): while the freeze is set, or once the deployment has moved, nobody is
queued for the deployment's brief; each active workspace's subscribers still are.

## In a workspace

Since 8.00.00 (3h-S10) a person has one brief per workspace: its own preferences, subscription, brief and card states.
A workspace's rows are one partition of the aggregates table, `WS#{ws}#BRIEF`
(`lambda/shared/briefing_store.py`):

| Sort key | Row |
|---|---|
| `USER#{sub}#{local day}` | A member's brief of that day (the row also carries its `day`) |
| `ORG#{scope_hash}#{UTC day}` | A scope group's org layer in the workspace |
| `SUB#{sub}` | The subscriber index the dispatch reads (only while the scheduled brief is on) |
| `PREF#{sub}` | A member's brief preferences |

- **Reads.** Every source of the build is read in the workspace: the feedback indexes and counters
  (`WS#{ws}#DATE#…`, `WS#{ws}#METRIC#…`), its categories and category access, its Radar, its company memory and the
  reader's personal memories there, its agents and its projects. Nothing of the deployment's or another workspace's
  is read.
- **Who.** The queue message names the workspace (`workspace_id`, from the request's resolved membership or the
  dispatch's walk). The worker re-checks the reader in Cognito and then their `MEMBER#` row and the workspace's
  status: someone who left the workspace, or a workspace that is not active, gets no brief (the row is marked
  failed). The workspace's admins see all its agents' decisions and its memory review queue in "Things to do".
- **Dispatch.** Each tick queues the deployment's subscribers (unless the migration closes that pass), then walks the
  platform's listing (`WORKSPACES`, one Query a page) and queues each active workspace's due subscribers. One
  workspace's failed pass is logged and counted (`BriefDispatchWorkspaceErrors`); the others still run.
- **Email.** SNS keeps one subscription per address and topic, so a person's address has one subscription whatever
  the number of scopes mailing them. Each scope's choice is its own through the subscription's filter policy,
  `{"sub": [<sub>], "scope": [<scopes>]}` (`lambda/shared/briefing_mail.py`): turning email on in a workspace adds
  it, turning it off removes it (that workspace's mail stops, every other scope's goes on), and the last scope off
  removes the subscription. The scopes are kept on the person's own row, `USERCTX#{sub}` / `briefing_email` (the
  subscription's ARN, a hash of its address, the scopes, a version every save checks), never in another
  workspace's rows; a workspace no longer active is dropped from the list at the person's next save. A subscription
  made before 8.00.00 is adopted by the first save that meets it, with `deployment` while the deployment's
  preferences mail it; after the cut-over default's brief is also published under `deployment` (its preferences are
  the deployment's copy), and default's own email off lets go of both. A filter SNS refuses at that moment (a
  subscription still pending, a throttle) is kept as `filter_stale` and applied at the next save or read. The email's
  own unsubscribe link removes the subscription for every scope. The mailed link opens the workspace
  (`/workspace/{slug}`).
- **Notices.** A settled brief's job notice is `brief_{ws}_{day}` in a workspace (`brief_{day}` for the
  deployment's).
- **Delete and export.** The workspace's hard delete sweeps `WS#{ws}#BRIEF` whole with its settings
  (`lambda/jobs/workspace_delete/sweeps.py`). An export leaves the briefs out (`not_exported.morning_briefs`): they are
  personal and rebuilt from the exported data.

## Home layout

- **Header**: the greeting, the brief's freshness, **Refresh** and **Settings** (a link to
  Account → Morning brief), and "Show setup checklist" once the checklist is off Home. The
  dashboard is one click away in the sidebar; "Open the dashboard when I sign in" is set on
  Account → Preferences.
- **Agent decisions** (live, not part of the brief build): one warn card per autonomous agent
  whose last run stopped for a person (`stats.last_run_status = needs_human`), with the reason,
  the step and when it stopped. The admins who may decide get **Make the decision**, everyone else
  **Review the run** (deciding is admin-only); both open `/agents/<id>/runs`. Since 8.00.00 they are
  the agents API's: inside a workspace its admins by their own membership (the deployment's `admins`
  group grants nothing there), outside one the deployment's `admins`. Home reads the same `/agents`
  query as the sidebar badge (refreshed every minute) and each waiting run. While these cards
  show, the brief's "agent runs waiting" row is left out of "Things to do". Each card has an
  **X** that closes it for that waiting run, for this user on every browser
  (`PUT /settings/my-onboarding {dismiss_decision_run: <run id>}`). Closing decides nothing: the
  run still waits on the agent's Runs tab and the sidebar badge still counts it, and a later run
  that stops for a person shows a new card.
- **Subscribe** (only while the user is not subscribed): a one-click "Subscribe to the morning
  brief" card above the brief — the default hour (8:00, or the stored one) in the browser's time
  zone — with a "Customise in Account" link; no settings fields on Home. Once subscribed it disappears.
  Its **X** closes it for good (`{subscribe_prompt: dismissed}`); Account → Morning brief still
  subscribes.
- **Brief settings** live on Account → Morning brief. Until the reader subscribes it shows
  the Subscribe control (pick the hour, then Subscribe) and the brief language; once subscribed:
  on/off (off unsubscribes), time, brief language, custom instructions and email.
- **Collapsible sections**: "Your setup checklist" and "How it works" have a
  chevron heading and start expanded. The checklist's and "How it works"' **Skip** are stored per
  user (`PUT /settings/my-onboarding {state: skipped}` / `{guide: skipped}`): a skipped section
  starts collapsed on every browser, and expanding it un-skips it (`state: active` /
  `guide: open`). "Hide for now" (one-day snooze) and "Don't show again" still take the checklist
  off Home; the hero's "Show setup checklist" brings it back.

`GET|PUT /settings/my-onboarding` (`lambda/shared/onboarding.py`): `{state: active | hidden |
dismissed | skipped, start_page: home | dashboard, guide: open | skipped, subscribe_prompt: shown |
dismissed, dismiss_decision_run: <agent run id>}`, each optional, at least one; a PUT changes only
the fields it names. The GET adds `hidden_until`, `updated_at`, `visible` (computed on the server
clock), `dismissed_decision_runs` (the 50 newest closed run ids) and the first-run `signals`. It
also takes and answers the person's role playbook (`playbook`, `playbook_done`) with its
signals, and its signals are the request's workspace's ([playbooks.md](playbooks.md)).

## Which language

The brief is written in the language the reader uses the app in, unless they explicitly chose a
brief language. The preferences row carries `language` and `language_source`:

- `ui` (the default): follow the app. Refresh sends the app's language (`POST
  .../refresh {language}`); when it differs from the stored one, the server stores it on the row
  (`language_source: 'ui'`) before the build, so the build, the next scheduled brief and the email
  use it. Subscribe records the app's language as `ui`. For a **subscribed** reader the SPA also
  moves a `ui` language when the app's language changes, without a Refresh (one `PUT
  {language, language_source: 'ui'}` when Home or Account loads the preferences).
- `chosen`: picked in **Brief language** on Account → Morning brief (shown to unsubscribed readers
  too). It wins for Refresh, the scheduled brief and the email. **Same as the app (<language>)**
  goes back to `ui`.

A row stored by a release before 5.17.00 has no `language_source` and counts as `ui`: Subscribe wrote every such
row with the reader's UI language, or the row holds the `en` default. A `PUT` naming `language`
without `language_source` is an explicit choice (`chosen`). The scheduled worker has nobody in
front of the screen and always uses the stored language.

## How a brief is built

The `voc-briefing` worker (VocProcessingStack, `lambda/briefing/`) builds one user's brief:

1. **Reader.** The user is re-checked in Cognito: the account must exist, be enabled and match
   the sub. Their scope comes from their current groups and category/source access (the same
   rules as `/feedback/access`); for a workspace's brief also from their membership there, whose
   admin role curates its memories and sees all its agents (`lambda/briefing/todos.py` `Reader`).
   A demoted admin gets a restricted brief straight away.
2. **Org layer, once per scope group per day.** A *scope group* is all the users whose category
   and source access is identical (`scope_hash`). The layer is stored at
   `BRIEFORG#{scope_hash}` / `{UTC day}` in the aggregates table and reused by every user of the
   group. It is rebuilt only when it is missing for the day, or when reviews arrived and it is more
   than 3 hours old.
   - **Facts come from code** (card providers, `lambda/briefing/providers.py PROVIDERS`). They read
     only the categories the scope admits: the per-category counters when every source is visible,
     otherwise the reviews themselves, filtered review by review (at most 3,000).
   - Code cards: *what's new*, *trending topic* (with up to 3 PII-redacted quotes), *sentiment
     shift*, and two **code-only alerts**: a category spike (today at least 5 reviews and twice its
     usual day) and an urgent jump (at least 3 urgent reviews this week, more than the week before).
   - **One model call** (`utility` surface, `shared/converse.py`) writes the words for the non-alert
     cards, using only their facts, plus at most 2 "idea to investigate" cards tied to them. It is
     grounded with SHARED company knowledge (company context and company memories,
     `shared/grounding.py`).
3. **Personal layer, one model call per build.** The "Things to do" cards are computed in code:
   - agent runs waiting in `needs_human` (the scope's admins see all its agents: the deployment's
     `admins` outside a workspace, the workspace's admins inside one; other users only their own);
   - memories waiting for review (the company queue for curators, the user's own memories for
     everyone);
   - the user's own MCP tokens expiring within 7 days.

   Then one call re-words and orders every card for the reader, in their language, and may add up
   to 2 personal notes. It uses their custom instructions, their own objectives and personal
   memories (PRIVATE grounding), and the names of the projects they own or are a member of.
4. **Scope check.** Before anything is stored, every card that names a category the reader cannot
   see is dropped. Quotes are only ever read from admitted reviews.
5. **Storage.** The brief is stored at `BRIEF#{sub}` / `{local day}` with `status`
   (`pending | ready | failed`), the cards and `card_state` (`seen | dismissed | acted` per card).
   Card ids are stable for the same fact on the same day, so the state survives a same-day refresh.

If a model call fails, the cards keep their code-written English titles: a brief is never lost to
the model. All text that came from people (quotes, instructions, memories, company context) goes to
the model as DATA blocks (`brief_facts`, `brief_instructions`, `memory`, `company_context`).

Card providers follow the contract in `lambda/shared/brief_cards.py`: `(BriefContext) ->
list[BriefCard]`, code only, no model. A provider that raises is dropped and the rest are kept.
Release watch (`shared/release_watch.py`) plugs into `PROVIDERS` as one more provider.

### Radar cards

`radar_cards` (`lambda/briefing/radar_cards.py`) is one more provider. It adds **at most 3 cards**
about the other brands Radar tracks ([radar.md](radar.md)), one of each kind, facts from code only:

| Card | When | Facts |
|---|---|---|
| `radar_release` | A tracked brand had a release filed since the scope group's previous brief (the org layer of an earlier day; at most 7 days back) | The brand with the newest one: up to 5 new releases (feature, release day, official or press), its cited URLs in `urls` |
| `radar_complaints` | A brand's share of negative reviews rose by at least 10 points, this week against the week before, with at least 10 reviews in each | Review and negative counts of both weeks, both shares, the top complaint theme (category / subcategory and count) |
| `radar_beats_us` | In the last 30 days a brand's positive share leads ours by the Radar page's 10-point margin, on at least 10 of its reviews | Up to 3 such categories, both positive shares and volumes |

Visibility is the Radar API's: a brand is used only when the reader may see **every** source tracking
it; themes and comparisons name only categories the scope admits (and the brief's scope check drops a
card naming any other); "where they beat us" is left out when the reader's source rule hides one of our
own sources. The brand list comes from one function, `effective_brands`. The worker reads `voc-radar`
(`RADAR_TABLE`) with GetItem and Query only. A deployment with no Radar brands gets no Radar card and
pays nothing more.

On Home a card's `urls` render as **Sources** links (absolute `http`/`https` only, new tab), and every
Radar card has **Open Radar**, which opens `/radar?brand=<key>`.

## Triggers

| Trigger | What runs |
|---|---|
| **Schedule.** EventBridge every 15 minutes runs `voc-briefing` (dispatch) | Reads only the `BRIEFSUB` partition (one row per subscribed user), then each active workspace's `SUB#` rows ([In a workspace](#in-a-workspace)). Each user whose local hour (`hour` + IANA `time_zone`) has passed today is claimed for the day with a conditional write and queued once. A missed tick is caught up later the same local day. |
| **Refresh** (`POST /settings/my-briefing/refresh`) | Anyone, no cap. Rebuilds only the caller's brief, and their group's org layer only if it is stale. **Free debounce:** if no review was processed since the last brief, that brief is less than 15 minutes old and the brief's language and custom instructions are unchanged, the answer is `up_to_date` with no work. A build that is already running answers `pending`. |

Builds run from the SQS queue `voc-briefing` (KMS, DLQ `voc-briefing-dlq` after 3 tries). They are
one message at a time, **at most 2 at once**, so briefs never crowd the shared Bedrock quota.
A `pending` build older than 15 minutes reads as `failed`.

## Cost

| | Per user per day |
|---|---|
| Not subscribed, never refreshes | nothing |
| Subscribed | 1 personal call, plus the org call of their group (shared by the whole group: a typical workspace has 1 to 3 groups, so 1 to 3 org calls a day) |
| Each Refresh that is not debounced | 1 personal call, plus 1 org call if the org layer is stale |

DynamoDB reads are bounded: per-category counters for 14 days, or at most 3,000 reviews.
The dispatcher is one Query of an empty partition every 15 minutes when nobody subscribed, plus one Query a page of
the platform's listing and one per active workspace.
That is 2,880 short Lambda invocations a month, within the free tier. There is no provisioned
capacity and no always-on compute.

## API (settings API, self only)

| Method | Path | |
|---|---|---|
| GET / PUT | `/settings/my-briefing` | Preferences `{enabled, hour (0-23), time_zone (IANA, validated), language (the 9 UI languages), language_source (ui \| chosen; a PUT naming language without it stores chosen), instructions (max 2,000 characters, screened for prompt-injection phrasing), email}` plus `email_status: off \| pending \| confirmed`. A PUT changes only the fields it names. |
| GET | `/settings/my-briefing/brief` | The newest brief (`status: none` before the first one) |
| POST | `/settings/my-briefing/refresh` | Optional body `{language}`, the reader's UI language (one of the 9; anything else, or another field, is a 400 naming the list). Used unless the reader chose a brief language ([Which language](#which-language)). Answers `{status: up_to_date \| pending, brief}` |
| PUT | `/settings/my-briefing/cards` | `{day, states: {card_id: seen \| dismissed \| acted}}` (at most 50) |

These routes live under the existing `/settings/{proxy+}`, so they add no API Gateway resource.
Preferences are stored on the user's own `USERCTX#{sub}` / `briefing` row; inside a workspace on their
`WS#{ws}#BRIEF` / `PREF#{sub}` row. Every route acts in the workspace `X-Workspace-Id` names (any member, the caller's
own rows only; a non-member gets the one 404), or on the deployment's rows without the header.

## Email

- One SNS topic, `voc-briefing-<account>-<region>`, encrypted with the platform KMS key.
- Each user has one email subscription with the filter policy `{"sub": ["<sub>"], "scope": [<scopes>]}`. Every
  message carries that `sub` attribute and its brief's `scope` (`deployment`, or the workspace's id), so each person
  gets only their own brief, of the scopes that mail it to them ([In a workspace](#in-a-workspace)).
- The address is **always the user's own verified Cognito email**, read with `AdminGetUser`. It is
  never taken from the request, so the widget cannot mail a third party. An unverified email is
  refused. The address is not stored: the row keeps the subscription ARN and a hash of the endpoint.
- AWS sends a confirmation email. The widget shows "pending" until the user confirms, then
  "confirmed". If the user clicks the unsubscribe link in an email, the next visit turns email off.
- **Email off, or brief off:** the scope leaves the subscription's filter; with the last scope the subscription is
  removed. A subscription still pending confirmation cannot be removed, but nothing is published to a user whose
  email setting is off.
- Only **scheduled** builds are mailed, never a Refresh. The email is plain text:
  - a fixed ASCII subject (`VoC morning brief - <day>`; SNS needs an ASCII subject);
  - the headline and summary;
  - one line per card;
  - at most 3 PII-redacted quotes, taken from the reader's own cards, so only from categories they
    can see;
  - a link to Home and a line on how to turn it off.

  No HTML and no emojis.

## Act buttons

Each card offers only the actions that fit it (`presetsFor`, `pages/Home/brief/briefCards.ts`): "Investigate" on
every card but "Things to do"; "Draft a PR/FAQ" on a spike, urgent, trending or sentiment card; "Compare with last
month" on a spike, trending, sentiment or "what's new" card; plus any action the
card carries. A button calls `openAssistant({prompt, context})`, which opens a **new** assistant
conversation with the prompt prefilled and the card's evidence ids on their own line. **Nothing is
sent.** The user reads the prompt and presses send, because a card can lead to a write (plan mode).
The draft lives in memory only (`useAssistantUiStore.pendingDraft`) and is never persisted.

"Things to do" rows link to Agents, Memory or Connect. Dismiss hides a card for the rest of the day; an "Undo" notice right after (8 s, held while hovered or focused) puts it back in its previous state.

## Privacy

- A brief is private to its reader: personal memories, objectives and instructions reach only the
  personal call, never the shared org layer.
- The org layer is shared only by users with exactly the same access.
- Quotes are PII-redacted with the platform's redaction helper before they are stored.
- The worker's code writes only the brief rows, their citation index (`BRIEFCITE`, below), its scheduled-run row and
  the recalled memories' `last_used_at`. IAM does not hold it to those rows: the role's PutItem and UpdateItem on
  voc-aggregates are table-wide (no `dynamodb:LeadingKeys`; `lib/stacks/briefing-worker.ts` `grantBriefingReads`),
  limited only by the `AUDIT#*` guard. It has no Scan, and one DeleteItem, pinned to the citation index's two
  partition forms (`BRIEFCITE`, one workspace id's `WS#{ws}#BRIEFCITE`): a brief row is never deleted. Its exact DynamoDB grants are pinned in
  `lib/stacks/memory-agents-dynamodb-grants.json` and enforced on every backend test. On voc-workspaces it reads
  the freeze and the mark, a reader's `MEMBER#` row and a workspace's `META` (the resolver's projections, never a
  member's email), and Queries the `WORKSPACES` listing only.

## Erasure

A trending topic card stores up to a few review quotes (`facts.quotes`, `[{feedback_id, text}]`) and every card the
ids it is built on (`feedback_ids`); the model that wrote the brief's words saw the quotes, so any title, body,
headline, summary or prompt may repeat, reword or translate one. Brief rows carry no `ttl`. An erasure reaches these
copies (TENETS.md D5; [source-policies.md](source-policies.md#retention-and-erasure)):

- **The citation index.** Every brief row is indexed by the reviews it cites, in its own scope and table
  (`lambda/shared/briefing_citations.py`): the deployment's one partition `BRIEFCITE` / `{feedback_id}#{brief pk}#{brief
  sk}`, a workspace's one partition `WS#{ws}#BRIEFCITE` / `{feedback_id}#{brief sk}`, each row naming its brief
  (`brief_pk`, `brief_sk`) and the build that wrote it (`generated_at`), no text. The worker puts a row's index rows
  first, then writes the row (reading back the one it replaced), then deletes the index rows of the reviews the new
  row no longer cites, only those written by the replaced row's build or an earlier one, so a build running beside it
  keeps its own. An indexed row says so (`citations_indexed`).
- **What an erasure does.** For each review it deletes, after the review's tombstone and before the review goes
  (`lambda/jobs/retention/briefs.py`, called by the item deleter), it marks the review erased in its scope's index
  (`{feedback_id}#ERASED`, a one-hour `ttl`), Queries that scope's index for the review (one Query, strongly
  consistent; never a Scan, never another brief), and in each brief row named: the erased quote leaves
  `facts.quotes`, the id leaves `feedback_ids`, and **every word the model wrote goes**, whichever card cited the
  review: each card's title goes back to the code's (`code_title`, stored beside the model's words since 8.00.00; a
  card stored earlier: a trending topic's from its facts, `Checkout is trending: 9 reviews this week`, any other
  "Brief text removed after an erasure") with an empty body, an idea and a personal note (every word the model's) are
  dropped, and the headline and summary are emptied. The citing cards and the row are marked `erased_evidence`
  `{count, job_id, mode, at}`; the reader's card states stay; the row is never deleted. The next build writes the row
  again from what is left: an erased org layer is never reused, and a Refresh of an erased brief is never "up to
  date". Then the review's index rows are deleted. Each changed row counts in `briefs_redacted` on the job and its
  audit row; a row a build rewrites meanwhile is read again, three times at most, then the job fails as
  `BriefKeptChanging` (run it again: the marks are idempotent).
- **A build that crosses an erasure.** A build may read a review before its erasure and write after it. Each writer
  reads the erasure marks of the reviews it just indexed (one strongly consistent BatchGetItem) and applies a mark it
  finds to its own row, as the erasure would: either the erasure's Query sees the build's index row, or the build's
  read sees the erasure's mark.
- **In a workspace.** A workspace's erasure reads and writes its own `WS#{ws}#BRIEFCITE` and `WS#{ws}#BRIEF` only,
  through the workspace layer (`lambda/shared/ws_repo.py`), which refuses any other key; an index row that names
  another scope's row is never followed. The hard delete removes both partitions whole.
- **Briefs written before 8.00.00.** They have no index rows. voc-retention indexes them itself, with no operator
  step (`lambda/jobs/retention/brief_backfill.py`): its `brief_citations` phase runs in every run of the
  deployment's scope, right after the review registries' check and before any delete, so no erasure deletes a
  review while a brief citing it is not indexed; and a daily retention window with nothing to retain starts it on
  its own (an async invoke of the worker, `mode: brief_citations`, chained until done), so a deployment with no
  erasure finishes it within a day of the upgrade. Each step reads one page of a Scan of voc-aggregates for the keys
  alone (its IAM grant: `dynamodb:Attributes` the keys, `dynamodb:Select` `SPECIFIC_ATTRIBUTES`), filtered to the
  `BRIEF#` / `BRIEFORG#` partitions, reads each row found by key, and indexes and marks one that holds cards and no
  mark (then applies any erasure mark, as above). Where it is lives in `BRIEFINDEX` / `CITATIONS` (`done` once its
  last page is read). The worker also indexes an org layer from before 8.00.00 that it reuses. The migration copies
  the index with the briefs into default (`brief_citations`, M2's `briefs` step), which refuses until the backfill
  is done (`brief_citations_not_indexed`).

Cost: an erasure costs one PutItem and one Query per review it deletes, plus one GetItem and one UpdateItem per brief
row that cites it and one DeleteItem per index row; a build, one PutItem per review its row cites (at most ten a
card), one BatchGetItem, and one DeleteItem per review it stopped citing. The backfill reads voc-aggregates once,
whole (a Scan is billed by what it reads), then one GetItem per deployment brief row.

## Try it

1. Sign in, open Home, press **Refresh**. The button shows "Generating...", and the cards appear
   when the build ends (a push notice, or a poll every 3 seconds without push).
2. Press **Refresh** again at once: "Your brief is up to date."
   Switch the app to Polski (Account → Preferences → Language & theme) and press **Refresh**: the brief is
   rebuilt in Polish. On Account → Morning brief, **Brief language** reads "Taki jak w aplikacji
   (Polski)"; pick English, press Refresh on Home: the brief stays English.
3. Press **Investigate** on a card. The assistant opens a new conversation with the prompt
   prefilled. Nothing is sent until you press send.
   On a Radar card, **Open Radar** opens the Radar page for that brand, and a release card's
   **Sources** open the cited pages in a new tab.
4. On Account → Morning brief (`/account/briefing`), **Subscribe** at the next hour, turn
   **Email me the brief** on and confirm the AWS email. The
   brief arrives after the next 15-minute tick past that hour.
