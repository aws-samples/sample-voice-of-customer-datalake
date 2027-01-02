# Account or Administration: where a setting lives

Two pages hold every setting in the app. **Administration** (`/admin`) holds the settings of the **software** and
is for administrators. **Account** (`/account`) holds **my** personal preferences and is open to every signed-in
user. This page lists what is on each, and the rule that decides where a new setting goes.

| | **Administration** (`/admin`) | **Account** (`/account`) |
|---|---|---|
| What | How the **software** behaves for everyone: brand, sources, taxonomy, privacy and access, models, workspaces, engineering agents, logs | **My** preferences: how the app looks, behaves and reports to me |
| Who | Admins only (`AdminRoute`). Every write is checked server-side by the scope's admin gate: outside a workspace the deployment's `admins` group, inside one that workspace's admin role (`require_agents_admin`, `require_erasure_admin`, …); the platform's own settings need a platform admin (`require_platform_admin`); what the server keys by workspace is also on a workspace's own pages for its admins (Workspace settings: its logs and, with the engineering agents, its Kiro key; the Data Explorer, `ScopeAdminRoute`) | Every signed-in user; every route is self-scoped (`USER#{sub}`, `/settings/my-*`) |
| Effect of a change | Every user, every agent, the ingestion and processing pipeline | Only the person who made it |
| Typical store | `voc-aggregates` `SETTINGS#*`, Secrets Manager, Cognito groups, CloudWatch/SNS | `/settings/my-*` rows keyed by the caller's sub, or this browser's local storage |

Open Administration from the sidebar (Administration section) and Account from the account menu (**My profile**).

## Administration: the tabs

Administration is one page of tabs (`frontend/src/pages/Settings/Settings.tsx`,
`adminTabs.ts`, `adminPaths.ts`; [Addresses](document-canvas.md#addresses)): a header (**Administration**, its one
line, the workspace the app is in, and the **search**: `/` focuses it), a row of tabs, and on a tab with several
sections the **section switch** under it (`SectionSwitch.tsx`), one section at a time. From `md` up the tabs are a
WAI-ARIA tablist (arrow keys, Home and End move and select; it scrolls sideways when it does not fit); below `md` they
are a select. A tab's panel starts with its one line; on **General**, the first tab, a compact **Needs attention**
strip (the sources a circuit breaker paused, the people with no way of working saved on a deployment that runs the
engineering agents (elsewhere nothing reads it), the AI models this account
cannot call, and the fine-grained tokens to replace while the Engineering agents tab is shown, which
leads to Agents → Connections, where each is replaced; nothing
while nothing does), and the tabs concerned carry a count badge. There is **no page-level
Save**: every card saves itself and says "Saved" until its next edit (`components/SavedStatus`), and its
unsaved-changes guard asks before its section (General's brand and theme: the tab) is left.

The eight tabs, in order (`adminTabs.ts` `TABS`; System stays last):

| Tab (`/admin/<tab>`) | Sections (`/admin/<tab>/<section>`) and cards (`#<card>`) |
|---|---|
| General (`general`) | Brand (`#brand`: names, handles, hashtags, URLs; says where the form brand is set); Default theme (`#theme`: the colour theme everyone starts with); In-app feedback (`#app-feedback`: the thumbs after key actions, the form they answer and the actions, off by default; [micro-feedback.md](micro-feedback.md)). Local dev builds only: the API endpoint, under Advanced (`#api`) |
| Sources (`sources`) | Source settings (`plugins`: the source cards, paused or failing first, credentials, schedules, circuit breakers, one opened at `/admin/sources/plugins/<source>`; inside a workspace, for a platform admin, the scope switch **This workspace \| Deployment**, `?scope=deployment`: the deployment's own sources, [multi-workspace.md](multi-workspace.md#the-deployments-data-sources-75000)); Integrations (`integrations`: the Figma and GitHub tokens); Email inbox (`inbox`); Radar (`radar`) |
| Taxonomy (`taxonomy`) | Categories (`categories`: AI generation, reprocess); Dimensions (`dimensions`) |
| Privacy & access (`access`) | Source policies (`policies`: profiles, PII, retention, restriction; the erasure panels `#erasure`); Users (`users`: one table of everyone who can sign in and **Invite person**, `/admin/access/users/invite`; a person's editor, a side sheet at `/admin/access/users/<username>`); Boards (`boards`: the [feedback boards](feature-requests.md), a board's editor at `/admin/access/boards/<boardId>`; Company domains `#domains`; Participant email `#participants`) |
| AI models (`ai`) | Per-surface model picker, model test, capacity |
| Workspaces (`workspaces`) | Inside a workspace: This workspace (`settings`: its name, brand, plugins, categories, dimensions, source policies, export and delete, the cards of its Workspace settings page) and Members (`members`); platform admins: All workspaces (`all`), Costs (`costs`: the estimated cost per workspace, [multi-workspace.md](multi-workspace.md#cost-per-workspace)) and Deployment brand (`deployment-brand`) |
| Engineering agents (`agents`) | While the Agents page and the engineering agents are on (the engineering agents are on by default, `-c engineeringAgents=false` opts out): Hard cap (`#hard-cap`, Agents › Spend's switch); Roles' models (`#models`: each role, the harness it runs on, Kiro or native, and its model, linked to its Registry card where it is chosen); Kiro CLI (`#kiro`: the Kiro API key of the scope the app is in, the deployment's or the workspace's own (each workspace has its own, also on its Workspace settings page for its admins, 8.00.00), stored or removed here, and the models its listing named); GitHub connections (`#connections`: Connections, where a repository is added through the App, a fine-grained token or a fork, Spend, the setup guide) |
| System (`system`) | Logs (`logs`: summary; system errors, validation failures, processing errors, scraper runs; alerts; inside a workspace the validation, processing and scraper views are its own trail, which its admins also find on its Workspace settings page without the deployment's system errors and alerts, 8.00.00); Version (`version`: the build stamps and the release notes) |

A tab or a section hidden from the caller falls back like an unknown one: an unknown tab opens General, an unknown
section its tab's first. No query names a place (only Source settings' `?scope=`). The Workspace settings and Members
pages (`/workspace-settings`, `/members`) stay for every member of a workspace, and a workspace's admins manage it
there: Administration is the deployment's administrators' only. Since 8.00.00 Workspace settings also gives the workspace's admins, on that page only, what
Administration alone showed them before: the workspace's own logs and its Kiro API key; and the Data Explorer
(`/data-explorer`, `ScopeAdminRoute`) opens for a workspace's admins, whether or not they are in `admins`.

Addresses of before keep working; each is replaced in place by its new form (the query kept):

| Address | Now |
|---|---|
| `/settings[/<rest>]` (the assistant's navigation links it) | `/admin[/<rest>]` |
| `/admin` (the earlier home) | `/admin/general` |
| `/admin/<tab>#<section>` | `/admin/<tab>/<section>` |
| `/admin/people[/<username>\|/invite]` | `/admin/access/users[/<username>\|/invite]` |
| `/admin/sources[/<source>]`, `/admin/sources/tokens` | `/admin/sources/plugins[/<source>]`, `/admin/sources/integrations` |
| `/admin/logs`, `/admin/version` | `/admin/system/logs`, `/admin/system/version` |
| `/admin/categories[/dimensions]` | `/admin/taxonomy/categories`, `/admin/taxonomy/dimensions` |
| `/admin/boards[/<id>]`, `/admin/boards/domains`, `/admin/boards/participants` | `/admin/access/boards[/<id>]`, `…/boards#domains`, `…/boards#participants` |
| `/admin/brand[/theme]` (the earlier General, Brand & appearance in it) | `/admin/general[#theme]` |
| `/admin/privacy[/erasure]` | `/admin/access/policies[#erasure]` |
| `/admin/platform[/deployment-brand]`, `/admin/access/workspaces` (earlier) | `/admin/workspaces/all`, `/admin/workspaces/deployment-brand` |
| `/admin/data-sources[/<source>]` | `/admin/sources/plugins[/<source>]` |

The paths already in this form (`/admin/access/users`, `/admin/taxonomy/categories`, `/admin/system/logs`, …) stay
as they are. Inside a workspace every path is prefixed `/workspace/<slug>` as before
(`/workspace/acme/admin/workspaces/all`).

### Users

The users API behind Privacy & access → Users (`lambda/api/users_handler.py`, rules in `lambda/shared/user_admin_guard.py`) keeps a deployment
administrable for every client (the SPA, the AI assistant, a plan step, a script). It answers **409**, and changes
nothing, when:

- an administrator changes their OWN role to non-admin (`PUT /users/{username}/group`), disables
  (`PUT /users/{username}/disable`) or deletes (`DELETE /users/{username}`) their own account:
  `You cannot change the role of your own account. Ask another administrator.` (`disable` / `delete` in place of
  `change the role of`);
- the target is the LAST enabled member of the `admins` group and the request demotes, disables or deletes it:
  `This is the last enabled administrator: make another user an administrator first.`;
- the target is the LAST enabled member of `platform-admins` and the request demotes, disables, deletes or revokes
  it (`PUT /users/{username}/platform-admin` with `{"platform_admin": false}`, the caller's own revoke included):
  `This is the last enabled platform admin: make another administrator a platform admin first.`;
- the request deletes the LAST member admin of a workspace and the caller is not a platform admin:
  `This user is the last admin of the workspace "…": make another member an admin there first, or ask a platform
  admin to delete the user and name a new admin afterwards.` A delete that passes removes the user's workspace
  memberships, each audited, before the Cognito account ([multi-workspace.md](multi-workspace.md#invites) → Invites).

It answers **403** when a caller outside `platform-admins` demotes, disables, enables, deletes or resets the password
of a platform admin (`Only a platform admin can disable a platform admin.`, and so on), or calls
`PUT /users/{username}/platform-admin` at all. That route grants (`true`, only to an administrator: 400 otherwise) or
revokes (`false`) the group; a demotion to `users` revokes it too. Every grant and revoke, a delete of a platform
admin included, first writes an `AUDIT#platform-admins` row in `voc-aggregates`, which records the attempt (a change
that then fails leaves the row) ([multi-workspace.md](multi-workspace.md) → Control plane). `GET /users` reports `platform_admin` per user.

The SPA and the assistant's `update_user` card check the own-account and last-admin rules before asking (the
platform-admin rules only the API checks); the API is the rule (TENETS.md tenet 4). A Cognito fault during the check answers the route's own fixed error message (500). Cognito has no
conditional write, so since 8.00.00 a demotion, a disable, a delete and a platform-admin revoke hold one lease around
their checks and their change (`lambda/shared/leases.py`, the `voc-aggregates` row `LEASE#admin_membership`): two
administrators who demote, disable or delete each other at the same moment no longer both pass them, the second
answers 409 ("Another change to the administrators is under way; nothing was changed. Try again in a moment.") and
changes nothing. A lease whose request died expires after 3 minutes. An account administrator can always restore an admin in the AWS
console.

**Two-step sign-in** exists only on a deployment with `-c requireMfa=true`
([deployment.md](deployment.md#required-mfa--c-requiremfa)). It is not a setting of Account or Administration: the
sign-in page sets up each person's authenticator app at their next sign-in (a QR code and its key, then the app's
first code) and asks for its code at every sign-in after that. Administration → Users has no control for it; an
administrator resets a lost phone's authenticator with the AWS CLI (`admin-set-user-mfa-preference`, the command in
deployment.md), and the person sets up a new one at their next sign-in.

## Account: five tabs

Each tab is a path, `/account/<id>` (`frontend/src/pages/Account/accountSections.ts`). `/account` opens Preferences,
the tab people come for most; the tab bar keeps its order, Profile first. An unknown id opens Preferences
too. Query links (`?tab=<id>`, `?section=<id>`, Company's `?tab=mine`) are not read.

| Tab (`/account/<id>`) | Cards | Store |
|---|---|---|
| Profile (`profile`) | Profile: name, email, username, role, groups (read-only); Change password; Sign out | Cognito |
| Preferences (`preferences`) | Language & theme (language, light or dark, colour theme: Workspace default or one of the themes); Setup checklist "Show on Home", start page ("Open the dashboard when I sign in"), "How it works" (`guide`); Assistant: desktop notifications (the same setting as the panel bell), "Reset bubble position"; Agent decisions by email (only with `-c emailFrom`: an email when an agent run waits for a decision the person sees on Home, off by default, one choice outside workspaces and one per workspace, its copy naming who is emailed there: the deployment's administrators or the workspace's admins); This browser: the API endpoint (read-only), "Reset local settings" | `voc-language`, `voc-theme`; `/settings/my-onboarding`; `voc-assistant-ui` `notify`, `voc-assistant-bubble`; `/settings/my-decision-email`; `voc-config` |
| Morning brief (`briefing`) | On/off, time, brief language, custom instructions, email to my verified address ([briefing.md](briefing.md)) | `/settings/my-briefing` |
| Objectives (`objectives`) | My own objectives and KPIs ([company-context.md](company-context.md)) | `/settings/my-context` |
| Access & tokens (`access`) | My access: role, category and source scope (read-only; an admin changes it in Administration → Privacy & access → Users); MCP tokens: a link to Connect, where tokens are created, audited and revoked ([mcp.md](mcp.md)) | `GET /feedback/access`; `/connect/tokens` |

Home's Settings button links to `/account/briefing`. The "Go to settings" buttons shown when no API endpoint is set
(Dashboard, Feedback Forms, Scrapers) link to `/account/preferences`, where This browser sits, because `/admin` would
turn a non-admin away.

Language, theme, the assistant settings and `voc-config` (the API endpoint, the header's time range and date basis)
live in this browser's local storage. They do not follow a user to another device. Since 8.00.00 `voc-config` is
each signed-in person's own (`voc-config:u/{sub}`, inside a workspace `voc-config:w/{slug}:u/{sub}`,
`frontend/src/store/configStore.ts`): a second person on the same browser starts from the defaults and never sees or
changes the first one's time range, date basis or cached brand, and "Reset local settings" leaves another person's
records alone. The shared record of earlier releases (`voc-config`) is read only while signed out and is not carried
into anyone's: it held UI preferences only, so each person picks their time range once more. Nothing on the server
changes.

## Where each setting lives

| Setting | Home | Notes |
|---|---|---|
| Profile (name, email, role, groups), password | Account → Profile | |
| Authenticator app (two-step sign-in) | the sign-in page | only with `-c requireMfa=true`: set up at the next sign-in; a lost one is reset by an administrator with the AWS CLI ([Users](#users)) |
| Language, light or dark, colour theme | Account → Preferences | the header theme toggle is a shortcut to the same light/dark preference; the colour theme "Workspace default" follows Administration → General → Default theme |
| My objectives and KPIs | Account → Objectives | |
| Morning brief: on/off, time, language, instructions, email | Account → Morning brief | Home keeps the brief, Refresh, the card actions and, while not subscribed, a one-click Subscribe with a "Customise in Account" link |
| Setup checklist, start page, "How it works" | Account → Preferences | Home keeps its in-place controls (Skip, Hide, Show setup checklist); both read the same preference |
| Assistant desktop notifications, bubble position | Account → Preferences → Assistant | the panel bell is a shortcut to the same setting |
| Agent decisions by email (8.00.00, only where the deployment sends email, `-c emailFrom`) | Account → Preferences → Agent decisions by email | off by default, one choice outside workspaces and one per workspace; Home's "needs your decision" card is the in-app side ([autonomous-agents.md](autonomous-agents.md#email-when-a-run-waits-80000-g258)) |
| My category and source access | Account → Access & tokens (read-only) | set by an admin in Administration → Privacy & access → Users (the person's editor) |
| Reset local settings | Account → Preferences → This browser | clears only this browser's `voc-config` |
| API endpoint | Administration → General → Advanced (local dev builds only) | Account → Preferences → This browser shows it read-only |
| MCP tokens, signed-in assistants | Connect (`/connect`) | Account → Access & tokens links there |
| Assistant web search | the assistant composer toggle | a per-conversation choice |
| Time range and date basis | the header selector on data pages | stored in `voc-config`; the default is the last 14 days by imported date |
| Personal memories | Memory → Personal | a working tool, not a setting |
| My conversations | the assistant sidebar | content, not a setting |
| Brand (name, handles, hashtags, URLs) | Administration → General | |
| In-app feedback (the thumbs after key actions) | Administration → General → In-app feedback | `GET /settings/app-feedback` (every member) / `PUT` (the workspace's admins; outside a workspace the deployment's); off by default ([micro-feedback.md](micro-feedback.md)) |
| Time-saved baselines (the leadership view's hours per artifact made by hand, and a note) | Insights → Leadership → Assumptions | `GET` / `PUT /settings/adoption` (the scope's admins, acting for themselves; outside a workspace the deployment's); defaults until set ([leadership-view.md](leadership-view.md)) |
| Role playbook (Product, Scrum master, QA, Engineering) | Home → Your setup checklist → Your first week | the person's own, like the checklist's state; grants nothing ([playbooks.md](playbooks.md)) |
| Default theme (the colour theme everyone sees until they pick their own) | Administration → General → Default theme | `GET /settings/appearance` (everyone) / `PUT` (platform admins, checked live: one colour scheme for the whole deployment, [Multi-workspace](multi-workspace.md#per-workspace-configuration)); everyone else, a plain admin included, sees it read-only |
| Data sources, credentials, schedules, circuit breakers | Administration → Sources → Source settings | the deployment's own: its Deployment scope (platform admins) |
| Design-system tokens (Figma and GitHub), Email inbox, Radar | Administration → Sources → Integrations, Email inbox, Radar | |
| Categories, AI generation, reprocess; Dimensions | Administration → Taxonomy → Categories, Dimensions | |
| Source profiles (PII, retention, restricted), erasure | Administration → Privacy & access → Source policies | |
| People: invite, roles, category and source access, flags (fallback owner, memory reviewer), way of working with AI, platform admin | Administration → Privacy & access → Users (a person's editor) | it is about other users |
| Feedback boards, company domains, participant email | Administration → Privacy & access → Boards | |
| Workspaces, the deployment's brand, the cost per workspace | Administration → Workspaces → All workspaces, Deployment brand, Costs | platform admins only |
| This workspace's own settings and members | Administration → Workspaces → This workspace, Members | also the Workspace settings and Members pages, for every member |
| The engineering agents' hard cap, each role's model, the Kiro API key, GitHub connections | Administration → Engineering agents | the hard cap is also on Agents › Spend; a role's model is chosen on its Registry card; the connections themselves, a fine-grained token's Replace token included, are on Agents › Connections, and the tokens to replace are listed here and counted in Needs attention |
| AI models per surface, model test, capacity | Administration → AI models | per-agent models are on the agent's Models tab |
| Logs, alerting, alert email recipients | Administration → System → Logs | ops recipients for the deployment, not personal notifications |
| App version and changelog | Administration → System → Version | |
| Company vision and objectives, design system, company personas | Company (`/company`) | shared knowledge: admins edit, everyone reads |
| Reports, transcripts and decks for the assistant (`#slug` in any chat) | Library (`/library`, the menu's Knowledge section) | shared content, not a setting: everyone reads and mentions it, a workspace's editors (anyone outside a workspace) upload; never feedback ([Documents Library](documents-library.md)) |
| Resolved problem marks | Problem Analysis | shared team state |
| Scrapers, feedback forms, agents and workflows | their own pages | feature objects, not settings |
| Plugin and menu visibility | `cdk.context.json` | deploy-time configuration, no UI |

## Placing a new setting

Ask three questions, in order:

1. **Does it change what other people see or what the platform does?** Administration.
2. **Is it about me (my profile, my language, my brief, my notifications, my tokens, my objectives)?** Account.
3. **Is it a working tool or shared content rather than a setting** (data explorer, scrapers, forms, memory,
   company context, projects, agents)? It keeps its own page; neither settings page duplicates it, at most it links
   there.

In Administration a new setting is a card on the tab whose job it serves (the groups above, `adminTabs.ts`), with
its own Save and its own "Saved"; a card a link must open gets a section id (`/admin/<tab>/<section>`).

A personal setting has one home, on Account. A feature page may keep a **shortcut** in place (the assistant's
notification bell, Home's subscribe card, the header theme toggle), and both places read the same preference, so
they never disagree. The brief email goes only to the account's own verified address.
