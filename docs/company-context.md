# Company context, personal objectives and the design system

This page covers what the AI features know about your company: its **vision and objectives** (company-wide), each
user's **own objectives and KPIs**, the **design system** prototypes follow, and the **company personas** projects
copy from. Everyone can read them; administrators edit the company-wide parts.

## Where to edit them

| What | Where | Who edits |
|---|---|---|
| Vision and company objectives | **Company** in the sidebar (Knowledge section, `/company`) → **Vision & objectives** | admins |
| Design system (tokens, guidelines, components, logo, references) | Company → **Design system** (`/company/design`) | admins |
| Company personas | Company → **Personas** (`/company/personas`; [project-workspace.md](project-workspace.md#company-personas)) | admins |
| My objectives and KPIs | **Account → Objectives** (`/account/objectives`) | each user, for themselves |
| Figma and GitHub tokens for design references | Administration → Sources → Integrations (`/admin/sources/integrations`; [below](#getting-the-figma-and-github-tokens)) | admins |

A project's **Product** tab (`/projects/{id}/product`) describes that one product. It shows the company context
and design system it inherits, read-only, with a link to the Company page.

## How the AI uses them

All of them travel as DATA blocks in the user prompt (`<company_context>`, `<design_system>`), never as system
prompt:

- **Research, PR/FAQ, PRD, prototypes, personas and agent steps** (shared outputs) get the company vision and
  company objectives — never anyone's own objectives — together with the company memories
  (`lambda/shared/grounding.py`, policy SHARED; see [memory.md → Who recalls what](memory.md#who-recalls-what)).
  Only **prototypes** get the design system, and an agent workflow's `final_review` node, which checks the
  prototype against it (`lambda/agents/nodes/final_review.py`): research, PR/FAQs, PRDs and personas never read it,
  because it describes how a prototype looks and a written document would otherwise treat reference summaries as
  requirements. For a prototype it is a choice: the Build prototype dialog's "Also read"
  list has a **Design system** box (on by default when one is set up; disabled with a link to Company → Design
  system when none is), sent as `use_design_system` on `POST /projects/{id}/build-prototype` — absent means on,
  so the agents runtime, the assistant and MCP keep reading it. The prototype's "Built from" footer says when it
  was read (`derivation.design_system_included`), and a revision keeps the base build's choice.
- **The company logo reaches prototypes too** (with the same **Design system** box). When a logo is uploaded, the
  prompt asks the model to write `<img src="__COMPANY_LOGO__">` wherever the company logo appears, instead of
  drawing its own; the document generator then replaces that placeholder with the logo itself as a `data:` URL
  (the prototype CSP allows `img-src data:` only), so the model never sees the image bytes
  (`lambda/shared/company_logo.py`). The type comes from the file's bytes (PNG, JPEG or WebP). A logo over 1 MB is
  left out (logged) and the model draws a wordmark as before; so does a build with no logo or with the box
  unticked. The inlined logo is marked (`data:image/png;voc=company-logo;base64,…`): a revision sends the base
  prototype back with exactly that image turned into the placeholder again (no other inline image), so the base
  HTML budget is spent on markup. When a revision has no logo to use, the prompt asks for a drawn wordmark, and a
  placeholder `<img>` the model still writes becomes the brand (or project) name as plain bold text (`<b>…</b>`,
  escaped and with no quotes, so it is safe inside a script string too). The prompt asks for the logo in at most
  two places (the header and a splash or sign-in screen), and the build enforces it: only the first two `<img>` tags
  naming the placeholder (in any letter case) get the image (each use carries it in the file again), a further one
  becomes the wordmark text, and a placeholder outside an `<img>` (a comment, CSS, a script) takes no place and
  becomes a transparent image. The derivation records it beside `design_system_included`: `company_logo_included`
  is `true` when the uploaded logo appears in the prototype, `false` when one is uploaded but does not (over 1 MB,
  written before the cap, unreadable, or the model placed none), absent when there is none or the design system
  was not read; the "Built from" footer says "Company logo" or "Company logo not used". A design system that holds
  only a logo is not recorded as `design_system_included`. The document generator role reads the uploaded logos
  only: keys named `logo_` + 12 characters + `.png`, `.jpg` or `.webp` under `company-context/design/` (IAM
  `logo_????????????` with each extension; not the references' previews)
  (`s3:GetObject`, VocCoreStack's `CompanyLogoReadPolicy` managed policy, attached in VocApiStack), and the same
  keys under one workspace id's `ws/ws_<26>/`. A workspace's prototype build reads its own design
  system and logo: its own row, and only a logo key under its own prefix (`shared/company_logo.py` `logo_keys`); a
  row naming another scope's key gives no logo and reads nothing. Which workspace's logo a job may read is held by
  that code, not IAM (soft isolation).
- **Category scope applies to the design system too.** Like the vision and objectives, guideline paragraphs,
  token entries and references whose text names a category the reader may not see are left out
  (`shared.scope_names.scoped_design_system`) — in `GET /settings/design-system` for a restricted caller and in
  the prompt of a document started by one.
- **The assistant** auto-injects a short `<company_context>` at the start of every run (`lambda/stream/src/assistant/runtime/company-brief.ts`):
  the vision (clipped), the company objective titles, and the caller's OWN objectives with their KPIs — read as the
  caller from `GET /settings/company-context` and `GET /settings/my-context` (keyed by the verified sub), at most
  2,000 characters (the vision clipped to 600). The `get_company_context`, `get_my_context` and `get_design_system`
  tools give the full detail; `update_company_context`, `update_my_context` and `update_design_system` are client
  tools, each applied only after the person approves its card.
- **MCP** (`/mcp/global`) has one tool here, `company_get_context` (the vision and company objectives). Since 8.00.00
  `design_system: true` adds the design system (tokens, guidelines, components, each reference's summary; no signed
  link, file key or design-tool token) and `my_objectives: true` the token minter's OWN objectives and KPIs:
  `GET /settings/my-context` reads the person a credential acts for (`voc:acting_subject`, from the stored token row,
  never the request: `_objectives_owner` in `api/settings_handler.py`), so a token reads its minter's objectives and
  no one else's, a token with no minter and an agent read none, and `PUT /settings/my-context` refuses every
  delegated caller (a person changes their objectives in the app). [mcp.md](mcp.md) → Tools.

| What | Route (settings Lambda) | Read | Write |
|---|---|---|---|
| Vision (markdown ≤ 20k) + objectives (≤ 50; horizon long / quarter / date) | `GET/PUT /settings/company-context` | everyone | admins |
| My objectives & KPIs (≤ 20 objectives, ≤ 10 KPIs each) | `GET/PUT /settings/my-context` | self | self (cannot touch company objectives) |
| Design system: tokens, guidelines, **components**, logo, references (≤ 50 active) | `GET/PUT /settings/design-system`, `POST …/logo` (a presigned PUT for the logo, PNG/JPEG/WebP ≤ 1 MB), `POST …/references`, `POST …/references/{id}/refresh`, `DELETE …/references/{id}` (archives) | everyone | admins |
| Company personas (Company → Personas; copied into projects, never linked; [project-workspace.md](project-workspace.md#company-personas)) | `GET /company-personas`, `POST …/generate`, `POST …/import`, `PUT/DELETE …/{persona_id}` (projects Lambda) | everyone | admins |
| Use a reference as the design system | `POST …/references/{id}/apply` → 200 `{draft, changes}` (nothing saved), `POST …/references/{id}/logo` → 200 `{logo_id, logo_url}` (nothing saved; `PUT` with `logo_id` saves it) | — | admins |
| Figma / GitHub tokens | `PUT /settings/design-system/integrations` | nobody (GET reports `{figma, github}` booleans only) | admins |
| User flags `fallback_owner` (admins only, at most one), `memory_reviewer`; the way of working with AI `ai_mode`, `ai_writing_prfaq`, `ai_writing_prd` ([ways-of-working.md](ways-of-working.md)) | `PUT /users/{username}/flags` (users Lambda); own mode `GET /users/me/ai-mode`, and for an admin `PUT /users/me/ai-mode` | admins (own mode: everyone) | admins |

Every editor on the Company page and on Account → Objectives (vision & objectives, design system, my objectives)
offers **Discard changes** beside Save while it holds unsaved edits: it drops the draft and shows the saved value again.

My objectives & KPIs (Account → Objectives) checks the draft before Save with the server's rules: a row
left blank is dropped, any other objective needs a title and any other KPI a name and a target (each text capped as
on the server). A refused field is marked and explained in place and nothing is sent; a 400 naming a field
(`objectives[0].kpis[0].target is required`) is shown on that field.

Storage: aggregates rows `SETTINGS#company_context`, `SETTINGS#design_system`, `USERCTX#{sub}`, `USERFLAGS#{sub}`
(`sk = config`). **In a workspace** (when the projects switch, `workspacesNative`, is on: on by default for a new
deployment, see [deployment.md](deployment.md#workspacesnative); [multi-workspace](multi-workspace.md)): its vision and objectives, each person's own objectives there and its design
system are its own rows, `WS#{ws}#SETTINGS#company_context`, `WS#{ws}#USERCTX#{sub}` (listed in
`WS#{ws}#USERCTX_SUBS`) and `WS#{ws}#SETTINGS#design_system` (`config` and `REF#{id}`; `lambda/shared/company_context.py`).
The routes above take the request's workspace from the projects seam (`api/settings_handler.py` `CONTEXT_ROUTES`):
its members read, its admins write (the deployment's `admins` group grants nothing there), each person writes their
own objectives, and a workspace that saved none has none. **Its design objects are its own too**:
the uploaded logo, a drafted logo ("Use this logo"), a reference's upload and the copies made when it is read (logo
previews, icons) live under `ws/{ws}/company-context/design/` and are signed, copied and (a
reference's archive) deleted there only, the delete recorded in the workspace's audit (`AUDIT#WS#{ws}`) before it
is made (no delete without its row), and the
settings worker reads a workspace's reference in that workspace (its event names it); another workspace's reference
id, or the deployment's, is the 404 of one that exists nowhere, and another scope's object is never signed or used.
**Its Figma and GitHub tokens are its own too**: its admins set and clear them with the same
`PUT /settings/design-system/integrations` (a string sets a token, `null` or `''` clears it; a change is recorded in
the workspace's audit, the fields only, before it is written), kept in the workspace's own credentials parameter
`/voc/ws/{ws}/credentials/_design_tools` (an SSM SecureString beside its plugins' credentials, no plugin's name; the
workspace's hard delete removes it with them), never the deployment's secret; its design system's `integrations` say
whether its own are set, and its Figma and GitHub references read with them (with none, a Figma file or a private
repository reads as one the reader cannot open; tokens that cannot be read now, an SSM fault or throttle, make the
refresh an error to try again). **Its website references and rendered logos too**:
`voc-design-capture` reads a workspace's website reference, and draws its repository's SVG or large raster
logo, in the workspace its event names (from the request's resolved membership, or the settings worker's own scope),
storing the copies under the workspace's prefix and recording on its row; nothing of the design system is refused in
a workspace. A workspace's prototype build reads the workspace's own design system and logo (above). A
workspace memory's objective alignment reads the workspace's own company objectives once the switch is on
([memory](memory.md)). Until the switch is on, every route is the deployment's. Uploads (screenshots png/jpg/webp ≤ 5 MB, HTML ≤ 2 MB, the logo png/jpg/webp ≤ 1 MB) go to the raw bucket under
`company-context/design/` (a workspace's under its `ws/{ws}/`) by presigned PUT and are kept when a reference is archived; the reference's logo
**preview** (`company-context/design/logo_preview_<ref id>.png|jpg|webp`, a copy made when it was read, and the
sanitised `.svg` beside it), and a website reference's copied icons (everything under
`company-context/design/icons_<ref id>/`, listed once), are deleted with the archive and their keys
(`preview_key`, `svg_preview_key`, `icons`) dropped from the row: every version and delete marker of each key, so a
repeat is safe; an S3 failure answers 503 with the reference already archived, and repeating the DELETE removes them.
The delete is recorded before it is made: a workspace's in its audit (`AUDIT#WS#{ws}`), the deployment's in
`AUDIT#delete` (since 8.00.00; after the delete before); a record that cannot be written is a `503`
(`delete_not_recorded`) with every copy kept, and repeating the DELETE records and removes them. A PNG, JPEG or WebP logo
over 1 MB is **made smaller, never refused for its size** (up to 25 MB): the browser decodes it and re-encodes it at
most 1024 px on its longest side under 1 MB, PNG first, then WebP, then 768 and 512 px (`pages/Company/logoImage.ts`, the ladder of
`pages/ProjectDetail/resizeImage.ts`; never JPEG, which would put a white box behind a transparent logo; a rung the
browser cannot encode, such as WebP where only PNG comes back, is skipped); one within 1 MB is uploaded as it is. A
file that cannot get under 1 MB, or cannot be decoded, is explained and nothing is uploaded. The company logo is at
most 1 MB for every client: the upload route (`POST /settings/design-system/logo`) and "Use this logo" refuse a larger
one with a 400 (`COMPANY_LOGO_MAX_BYTES`, `lambda/shared/design_logo.py`), so the API and MCP get the same result as
the web app and every saved logo fits a prototype. The logo picker also takes an
SVG (≤ 1 MB): the browser draws it to a PNG (longest side 1024 px, transparent background) and uploads only that PNG, so
the API still never receives an SVG. The SVG is loaded into an `<img>` from a `data:image/svg+xml` URL, never a
`blob:` one: the site's CSP allows `img-src 'self' data:` only, so a blob URL is blocked; an SVG the browser cannot convert (some browsers refuse one with a
`<foreignObject>`, or one without a size) is explained with "export it as PNG and upload that". The deployment's Figma and GitHub tokens live
in the SSM SecureString `/voc/design/integrations` (`/<prefix>-voc/…` on a prefixed deployment; standard tier, no monthly fee,
the deployment's KMS key; kept on stack deletion unless `-c protectData=false`; since 8.00.00, `lib/utils/deployment-parameters.ts`), JSON
`{figma_token?, github_token?}`; a workspace's in its own parameter (above), the same JSON. Before 8.00.00 they lived in the
Secrets Manager secret `voc/design-integrations-<account>-<region>`: the 8.00.00 deploy copies its value into the parameter
once, and the secret is retired ([deployment.md](deployment.md#upgrading-to-80000-secrets-to-ssm)). A save reads the stored tokens first and
never overwrites a value it cannot read (500).

Infrastructure: the settings role gains `ssm:GetParameter`/`PutParameter` on that one parameter (the deployment key's
Decrypt and Encrypt through SSM for that name alone) and
S3 read + put on `company-context/*`, and one delete: `s3:DeleteObject`, `s3:DeleteObjectVersion` and
`s3:ListBucketVersions` on `company-context/design/logo_preview_*` and `company-context/design/icons_*` only (the
archive's clean-up of the copies made at read time, every version; the icon folder is listed through the
`s3:ListBucket` on the bucket ARN that the `company-context/*` read grant includes, pinned in
`lib/stacks/api-stack-lambda-iam.test.ts`); and for a tenant workspace's design objects `s3:GetObject` and
`s3:PutObject` on `ws/{one id}/company-context/design/*`, and the same delete on that prefix's `logo_preview_*`
and `icons_*` only (`WORKSPACE_DESIGN_PREFIX`, one workspace id per pattern, never `ws/*`); and
`ssm:GetParameter`/`PutParameter` on `/voc/ws/{one id}/credentials/_design_tools` only, with the deployment key
through SSM for that name (`lib/utils/workspace-secrets.ts` `grantWorkspaceDesignToolsReadWrite`; no plugin's
credentials, no delete). The other way round, the integrations and scrapers APIs' grant on every plugin's
`credentials/*` would reach that name too: since 8.00.00 an explicit Deny on `credentials/_*` (their
`ssm:GetParameter`/`PutParameter`, and `kms:Decrypt`/`Encrypt` for those names by the parameter's encryption context)
keeps them off it in IAM, and their status read lists the path without decryption. Its environment gains
`DESIGN_INTEGRATIONS_PARAMETER`, `DEPLOYMENT_PARAMETER_KEY_ARN`, `DESIGN_CAPTURE_FUNCTION`,
`RAW_DATA_BUCKET`, `WORKSPACE_PARAMETER_PREFIX` and `WORKSPACE_PARAMETER_KEY_ARN`. The users Lambda's aggregates grant
stays item-level (`GetItem`, `PutItem`, `BatchGetItem` and the cache version bump).

## Components

The design system carries `components` (≤ 30) beside the tokens, so prototypes copy what a Button, an
Input or a Card actually look like instead of guessing. One validator (`shared/design_components.py`)
serves `PUT /settings/design-system` (400 naming the field) and a reference's `extracted_design` (an invalid
part is dropped, never an error):

```
{name ≤ 60 (unique, case-insensitive), description ≤ 300,
 variants ≤ 8: [{name ≤ 40,
   styles: {background?, color?, border_color?        a CSS colour, or "var:<token name>" (a colour token)
            border_width?, radius?, gap?, height?,     a CSS length
            width?,
            padding?                                   1-4 lengths
            font_family?, font_size?, font_weight?, letter_spacing?, text_transform? (none|uppercase|capitalize),
            shadow?},                                  ≤ 200, colour functions only (no url(), no expression())
   hover?: {background?, color?, border_color?, shadow?},
   focus?: {outline? ≤ 80, border_color?, shadow?}}],      the focus ring: outline, ring border colour, glow
 example_html? ≤ 2,000}
```

Unknown style keys are dropped. The editor (Company → Design system → Components) mirrors these rules in `frontend/src/api/designComponents.ts` — the same keys, 8 variants, the focus ring's border colour and glow under "Hover and focus" — so an applied reference's components survive Save unchanged. **`example_html` is rebuilt server-side by a deny-by-default sanitizer**
(`shared/html_sanitizer.py`): only `div span button a input label p h1-h6 ul li img` and the SVG basic shapes
survive; only `class style type placeholder role aria-* alt` attributes, `href` when `https://…` or `#…`, `src`
when `https://…` or a raster `data:image/…;base64`; inline styles lose any declaration with `url()`,
`expression()`, a backslash escape or `@`; `script`, `style`, `iframe`, `object`, `form` and their kin are
dropped with their content, every `on*` handler and `javascript:` URL is gone, and text is re-escaped. The app
never renders it in its own document (the editor uses a sandboxed iframe).

Prompts: `design_system_text` adds a **Components** section after the guidelines (≤ 4,000 of the block's 12,000
characters; each component cut to its share, then left out when nothing fits; long guidelines are cut so the
section still fits): per component its name, description and each variant's styles as `key=value`, then `hover:`
and `focus:` — never the HTML. The prototype instruction tells the model to use these styles for the buttons,
inputs, cards, tabs and badges they name, `var:<name>` being that colour token. Category scope applies: a
component whose name, description or a variant name names a hidden category is left out of GET and the prompt.

## References: what is read, and the extracted design

A reference is one of `website` (a live page), `github`, `figma`, `html` (upload) or `screenshot` (upload).
Each is processed in the background (`status` `pending` → `ready` | `error`) into a short
`extracted_summary` (what prompts read) and, when anything was found, an **`extracted_design`**.
A link is read from its `POST …/references`. An upload's create answers its presigned PUT; once the PUT ends, the
client makes the **upload-complete call**, `POST …/references/{id}/refresh`: it checks the file is in the bucket (one
HEAD) and starts the read. When the file is not there (the PUT failed, or the call came first), the reference is marked
`error` with "The file did not arrive; add the reference again" and the answer is a `409` `not_uploaded`, with nothing
read. The web app makes the call after every PUT, and offers **Fetch again** on an upload that is read or failed (it
reads the file again). Before 8.00.00 the web app never made it, and an uploaded screenshot stayed `pending`
("Reading…") until someone called the route by hand:

```
{colors: [{name, value}], typography: [{role, family, size?, weight?}], spacing: [{name, value}],
 radius: [{name, value}], guidelines_md, components: [Component] (≤ 30, the shape above),
 logo: {source_url, content_type, preview_url?, svg_preview_url?, rendered?} | null,
 icons: [{kind, sizes, content_type, url, svg_url?, source_url}] (website only),
 source: computed_styles | repo_files | figma | html | screenshot}
```

Every value passes the token editor's own rules (`shared/company_context.py` `is_css_color` / `is_css_length` /
`is_font_family` / `is_font_weight` — colours may be `#hex`, `rgb()`, `hsl()`, `oklch()`/`oklab()`/`lab()`/`lch()`
or a keyword) and the injection check; an invalid entry is dropped, never stored. Each list holds at most 40
entries, `guidelines_md` at most 20,000 characters. The logo is only a candidate (PNG, JPEG or WebP; SVG is
refused). **Why SVG stays refused:** an SVG is a document that can carry script and external references, and
every consumer of the company logo is raster-only — the upload types, "Use this logo", the preview copy and the
Bedrock image blocks (PNG / JPEG / GIF / WebP). Rasterising needs a native renderer (cairo / librsvg) that no
Lambda layer carries, and serving a sanitised SVG from the app's CDN would put an active document type on it.
So an SVG logo is only ever **drawn by the managed browser** (`voc-design-capture`) and used as a PNG; its sanitised
markup is kept beside it only as a download-only file in the bucket, never served from the app (see "Every copy is local" below). A
repository whose only logo is an SVG (`*logo*.svg`, or the one SVG in a `public/` directory) has it read through
the GitHub contents API (the token's path, so a private repository works; ≤ 1 MB), rebuilt deny-by-default
(`shared/design_svg.py`, below) and handed to `voc-design-capture` once the reference is recorded as ready
(`shared/design_logo_render.py`, async event `design_logo_render` with the sanitised markup and the read's
`fetched_at`). The worker sanitises it again, draws it as an `<img>` from a `data:` URL in a fresh `about:blank`
tab (one short browser session, the same render and PNG checks as below), stores the PNG as the preview (and the
sanitised SVG beside it) and sets
`logo: {source_url: <raw.githubusercontent.com URL>, content_type: image/png, rendered: true}` — only while the
reference is still `ready` with the same `fetched_at` (a refresh or an archive in between wins). When it cannot be
drawn, or the hand-off cannot start, the guidelines get a `## Logo` note naming the file and asking for a PNG /
JPEG / WebP export (as they always do in a deployment without the capture function).
**The SVG sanitiser** (`shared/design_svg.py`) refuses a `<!DOCTYPE`, entity or processing instruction before
parsing (and the expat parser refuses them again), keeps only drawing elements (shapes, groups, gradients, clip
paths, masks, text, `use` / `symbol`) and presentation / geometry attributes; `script`, `foreignObject`, `style`,
`image`, `a`, `animate` / `set` go with their content, every `on*` handler goes, `href` survives only as `#id`,
`url()` only as `url(#id)`, and the root gets a width / height (its own, the measured box, else its `viewBox`);
at most 100,000 characters out. **A live website's logo is picked by a model and photographed by the browser**
(`lambda/design_capture/`; on a 64-site sample it found a clean, correct logo on all 61 the browser could read, where
a fixed ranking — header image, touch icon, `og:image` — was right on 28):

1. **Candidates** (`page_logo_candidates.py`, one evaluate before the design screenshots): every visible element
   whose box starts in the first 520 px, in reading order, at most 30: `<img>`, outermost inline `<svg>`, an element
   painted with a CSS `background-image` (a logo file or a sprite), and a home link or `*logo*` element drawn with
   short text only — the document AND every open shadow root (web-component headers). Each carries its box, `alt` /
   `aria-label` / `title`, its link's label, whether it is in the header, links home or sits in a cookie / consent
   banner, and a short class chain; the `<head>` touch icons and favicons are listed apart. `og:image` is never a
   candidate (a share card). The answer is untrusted and re-checked in Python.
2. **The pick** (`logo_pick.py`): the header photographed with every candidate outlined in pink and numbered (the
   marks in a closed shadow root, removed after the photo), plus the candidates' list, both fenced as `<reference>`
   DATA, go to ONE Converse call on the **enrichment** surface (about 2,500 input tokens; it starts no later than
   50 s into the 120 s session and gives up after 25 s, and a failed call falls back to the rules). The answer may only
   NAME a listed number (or a listed `<head>` icon kind, or no logo): text a page plants in an `alt` or a class can
   at most make it pick another of the page's own elements, never a URL. When the call fails or answers anything
   else, scoring rules decide (home link, logo wording, in the header, near the top, logo-shaped, never a glyph icon
   or a consent-banner image), then the touch icon; nothing qualifying means **no logo**, never a guess.
3. **The photo** (`logo_isolate.py`): the picked element is drawn ALONE in the page tab — `visibility: hidden` on
   the root and on every other element that still paints (a consent backdrop), ancestor filters / opacity / blend
   modes neutralised, a transparent default background — shot at 1x to 4x (its longest side towards 640 device px,
   the page's `devicePixelRatio` counted), then trimmed to its painted pixels in a fresh `about:blank` tab
   (`logo_render.trim_png`), checked by its bytes and kept within 1 MB (shot again smaller). Every change is undone
   afterwards. The element is listed again first, so a header that re-rendered is still found (same kind, same place
   ±4 px; the same number, then the same file, wins a tie); when it is not there any more, nothing is photographed
   (an `<img>` falls back to its file below). A **light** logo made
   for a dark header (painted pixels averaging a luminance over 0.8) is drawn on the colour behind it (at least 0.3
   darker) or on a neutral `#1f1f1f`, with a margin, so it stays visible on a white prototype; that colour is kept on
   the stored reference as `logo.backdrop`. The tab must still show the read page's origin (a page may navigate
   itself; checked again in the same evaluate that isolates the element): else only an
   `<img>`'s own file is read.
4. **Fallbacks and the SVG copy** (`page_logo.py`): an inline `<svg>` that paints nothing alone is drawn from its
   sanitised copy instead (below); an `<img>` that cannot be photographed alone is read from its own file, always
   through the SSRF-guarded fetch (every redirect re-checked): an `.svg` is downloaded (≤ 1 MB, an SVG by its bytes),
   sanitised and drawn by `logo_render.py` from a `data:` URL in a fresh `about:blank` tab (the browser never fetches
   the address), a raster is downloaded by `raster_logo.py`. A CSS background is never downloaded (it may be a
   sprite). An inline `<svg>` is serialised with each element's computed fill / stroke / opacity and the root's
   colour, and a sprite's referenced `<symbol>`; the copy of an `<img>`'s `.svg` is its sanitised download. Either is
   kept as the download-only copy.

The pick runs before the design screenshots (the page untouched), the photo after them: isolating restyles the page,
so nothing reads it afterwards (the page is first scrolled back to the top and given 1 s, for a sticky header that
hid on scroll). The PNG is stored as the preview `company-context/design/logo_preview_<ref id>.png` and recorded as
`{source_url, content_type: image/png, rendered: true, preview_key, svg_preview_key?}` (`source_url` is
the element's https file, else the page); a downloaded raster file goes the same way through `store_preview`
(≤ 2 MB, type decided by its bytes). The stored row also keeps, as provenance, `backdrop?`, `picked_by`
(`model` / `rules` / `head_icon`) and `pick_model` (the model id that answered), so a model-made choice stays
traceable; GET returns them inside the logo (the web app ignores them). A logo the design vision call proposes is dropped: the logo is only ever the one
the session read. Any failure means no logo, never a failed capture; each step logs one short reason, never a URL.
GET returns `logo.preview_url`, a short-lived signed URL like `logo_url` (the key itself never leaves the API).
A reference's `fetched_at` is the time its read FINISHED, ready or failed.

**Every copy is local.** What a reference shows comes from the private raw bucket, so a design never breaks or
leaks a request when the source site changes; the stored design names a web address only as provenance
(`source_url`).

- **The sanitised SVG beside the PNG.** Whenever an SVG logo is drawn (a website's header / og-image `.svg`, an
  inline `<svg>`, a GitHub repository's SVG), the sanitised markup (`shared/design_svg.py` output) is kept at
  `company-context/design/logo_preview_<ref id>.svg` and recorded as `logo.svg_preview_key`; GET returns
  `logo.svg_preview_url`. It can never run as a document: the object carries `Content-Type: image/svg+xml` and
  `Content-Disposition: attachment`, the signed URL asks S3 for the same two response headers
  (`shared/design_assets.py`), it is served from the bucket's origin, never the app's, and the reference preview
  offers it only as a **Download SVG** link. The model reads the PNG. The sanitiser also carries the file's
  own `<style>` sheet over before dropping it (`shared/design_svg_style.py`): simple `.class` and element rules
  become presentation attributes (a class rule over a type rule, never over the element's own `style`), checked like
  every other attribute, so a tool-exported logo keeps its colours in both the PNG and the copy.
- **Icons.** A website capture copies the page's icons — `<link rel=icon | apple-touch-icon | mask-icon>` with their
  `sizes`, the web manifest's icons and `/favicon.ico` when the page
  declares no icon (`og:image` never: a share card) (`lambda/design_capture/page_icons.py`) — into `company-context/design/icons_<ref id>/<sha-256
  prefix>.<ext>` (`shared/design_icons.py`): at most 12 files, ≤ 2 MB each, at most 16 URLs tried within 20 s of the
  session, every fetch through the SSRF-guarded `fetch_public_url`, the type decided by the bytes (PNG, JPEG, WebP,
  GIF, ICO; an HTML page or anything else is skipped), identical files kept once. An SVG icon is sanitised and drawn
  to a PNG like the logo (at most two), both kept; one that cannot be sanitised or drawn is skipped. The design
  records `icons: [{kind, sizes, content_type, key, source_url, svg_key?}]`; GET swaps the keys for signed `url` /
  `svg_url`, and the reference preview shows them as thumbnails. Without a bucket nothing is fetched.
- **Snippets, guidelines and fonts.** Component snippets keep `img src` only as `https://…` or a raster
  `data:` image and CSS without `url()` (`shared/html_sanitizer.py`, `shared/design_components.py`); the guidelines
  lose every remote image (`![alt](https://…)` keeps its alt text, an `<img>` tag goes; links stay, nothing loads
  them). **Fonts are family
  names only:** no font file is ever copied (font licences rarely allow redistribution).

| Kind | How it is read | Runs on |
|---|---|---|
| `website` | The AWS-managed AgentCore browser opens the page (one session, at most 120 s). ONE in-page evaluate reads the `:root` custom properties, the computed styles of body/headings/links/buttons/inputs/nav/header/footer/cards, the most-used colours, lengths and fonts, and **component samples**: per kind (buttons grouped as filled / outlined / text, links, inputs/textareas/selects, cards with a border or shadow, nav/header, `[role=tab]`, badges/chips/pill spans, tables, dialogs) up to 3 visible, distinct elements with their computed styles in the component keys and a trimmed `outerHTML` (≤ 600), plus the `:hover` / `:focus-visible` rules of same-origin stylesheets (`:hover` cannot be computed; cross-origin sheets are skipped). Filled buttons are sampled one per background (at most two, so an outlined / text button keeps a slot) and named `primary` (a coloured fill), `inverse` (light neutral) or `neutral` (dark): a purple call-to-action and a white nav button are two variants. State rules are read when their selector names a known kind OR a class a sample carries; their `var(--x)` values are resolved through the page's `:root` properties, and a rule goes on a sample only when its SUBJECT (the compound after the last combinator; pseudo-elements excluded) matches that element — all its classes on the element, its tag the element's tag; `.site-nav a:hover` is skipped (the ancestry is unknown). Then ONE vision call with up to THREE screenshots (`lambda/design_capture/page_shots.py`, `shared/design_vision.py`): the page above the fold, the header region (≤ 240 px tall; the top 160 px without a header element) and the footer region (scrolled to, ≤ 600 px tall; skipped when it already sits in the first screen), each clipped and scaled by the browser so the model reads it without resizing it (longest side ≤ 1568 px, ≤ 1.15 megapixels, at most 2×), as PNG when ≤ 1.5 MB and otherwise the same clip as a JPEG at quality 90; the prompt names each image, a header or footer failure only drops that image, and about 2,700 input tokens of images go in for a typical page (≤ 3,550). The model returns components grounded in the measured values. **The measured components win over the model's** (`shared/component_overlay.py`, by component name; a variant matches by name, else by background): their styles and focus keys override the model's, their hover REPLACES it (hover is invisible in a screenshot, so only a CSS rule is evidence — a model-guessed hover is dropped), the model's other variants follow (≤ 8), the model's description is kept and a measured snippet fills a missing `example_html`. Spacing tokens never come from layout: the page reports its centring margins (computed left = right > 0, e.g. `margin: auto` around a max-width column) and a spacing value equal to one (± 0.5 px), or a fractional px the page never measured, is dropped (`page_spacing.py`) | `voc-design-capture` (VocIngestionStack, 5 min) |
| `github` | ONE `git/trees/{ref}?recursive=1` call ranks the whole tree: token files, Tailwind v4 theme/palette CSS, font faces, Tailwind configs, entry CSS, design docs and `.kiro/steering/*design*` (up to 12 files × 20k; the README only when nothing else exists). CSS custom properties are parsed without a model. Up to 8 UI component sources are read too (`components/ui.tsx`, then `components/ui/{button,input,card,badge,tabs,dialog,select,…}.*`; a source that fails is skipped): `cva()` variant maps, class-string maps and `a ? '…' : '…'` chains become variants, and the common Tailwind utilities are resolved to the parsed tokens without a model (`bg-accent` → the accent colour, `rounded-lg` → `--radius-lg` or 0.5rem, `px-4` → 16px, `text-sm`, `font-semibold`, `w-9` → 36px, `shadow-[…var(--x)]`, `hover:`; `shared/tailwind_components.py`). `shadow-sm` / `shadow` / `shadow-2xl` take the repository's own `--shadow-sm` / `--shadow` / `--shadow-2xl` when it defines one (resolved through its `var()`s), Tailwind v4's default otherwise; `color-mix(in srgb|oklch, …)` with literal colours and `transparent` is computed to an `rgba()` / `#hex` (`shared/css_color_mix.py`; anything else is kept as written). Plain CSS component classes are read the same
way (`shared/css_component_rules.py`): `.btn { @apply …; }`, `.btn-ghost { background: …; color: var(--x) }`,
`.btn-primary:not(:disabled):hover`, `.input:focus-visible { outline: …; border-color: …; box-shadow: … }` (the whole focus ring), `.badge-ok` … `.badge-aim` (every tone a variant), `.tab-active`,
`.switch-on` — one component per class family (`btn`/`button`, `input`, `textarea`, `select`, `badge`, `tab`,
`card`, `switch`, `icon-btn`, `menu-item`, `link`, `dialog-panel` …), a `.<family>-<word>` class being a variant
only when the word is a variant word (primary, secondary, ghost, danger, ok, warn, active, on …; sizes such as
`-sm` and parts such as `-knob` are not — a part's styles go into the component's description, e.g. `Knob: height=16px, width=16px, …`); a UI source's own variant wins over a CSS class of the same name.
Stylesheets are parsed whole (up to 400k characters; the model's digest still gets 20k per file).
**Theme variants:** the token groups hold the default theme (the first declaration wins; Tailwind v4's
`@theme inline { --x: var(--x) }` self-aliases never count). The design system has one colour set, so the other
themes (`[data-theme="…"]`, `:root[data-mode=light]`, `html.dark` / `.dark`, `@media (prefers-color-scheme: …)`)
are kept as a `## Theme variants (read from the CSS)` section of `guidelines_md`: per theme a table of every
colour token whose value differs from the default (`shared/css_theme_modes.py`), which the generators read with
the rest of the guidelines. A text call then returns the components in the shape above; **the parsed components win over its version** the same way as a website's measured ones (`shared/component_overlay.py`). Logo: the best `*logo*` PNG/WebP (a `raw.githubusercontent.com` URL) | `voc-settings-assist` |
| `figma`, `html`, `screenshot` | One model call reads the Figma file, the uploaded HTML or the screenshot and answers with the summary and the structured design (HTML also has its CSS custom properties parsed) | `voc-settings-assist` |

**Security of the live-website path.** The URL must be https and passes the SSRF guard (`shared/url_policy.py`
`validate_url`: resolved, every address public) when the reference is created and again in the worker. After
navigation and redirects the FINAL URL is checked the same way (http(s) only, no private, loopback or link-local
address); a page that ends anywhere else is refused before anything it shows is read. The browser runs in AWS's
managed sandbox, outside the platform's network. A bot wall is reported (`The site blocked the secure browser
(Cloudflare) …`), never read as a design. A failed page says what happened and what to do next
(`lambda/design_capture/page_outcome.py`): a bot challenge or HTTP 401 / 403 / 429 is **blocked** (upload a
screenshot or the HTML instead), 404 / 410 is **not found** (check the address), 5xx is a **site error** (try
again later, or upload a screenshot or the HTML) and any other 4xx a **refused request**. The capture log's `Design capture finished` line names the
reference id, the page's host (never the URL, so no credentials or query), the managed browser session id, and on
failure a `reason` code and the `http_status`. Page text and statistics reach the model fenced as DATA.

**When a site will not let the capture browser in.** The capture opens the page in the AWS-managed browser
(`aws.browser.v1`: no Web Bot Auth signature, no saved browser profile, no stealth settings), as one visitor from an
AWS address. Many large sites answer such a browser with a bot wall instead of the page, and the platform does not try
to get past one. The reference then shows **Failed** with the reason in its row, and **Fetch again** in its ⋯ menu:

| What the site answered | What the row says |
|---|---|
| A bot challenge, 401, 403 or 429 (8.00.00 live run: an airline's site, 403 "Access Denied") | "The site blocked the secure browser (HTTP 403); upload a screenshot or the HTML instead" |
| A 5xx (the same run: a large retailer's 503 on every try, its bot page) | "The site answered with an error (HTTP 503); try Fetch again later, or upload a screenshot or the HTML instead" |

Fetch again reads the page again (a passing outage clears), but a site that walls the browser answers the same each
time. **The way round is a screenshot or the HTML**: open the page in your own browser, take a screenshot of it (PNG,
JPEG or WebP, ≤ 5 MB; the whole first screen, the header and the footer read best) or save it as HTML (≤ 2 MB), and add
it as a `screenshot` or `html` reference. One model call reads it into the same summary and structured design
(colours, type, spacing, radius, components); a screenshot gives no logo file, so upload the logo itself under
**Logo** (Upload logo). The upload is read once the file lands ([References](#references-what-is-read-and-the-extracted-design)).

**Apply.** `POST …/references/{id}/apply` merges the reference's `extracted_design` into the CURRENT design system
and returns the draft without saving: a token with the same name (role, for typography) is replaced in place,
new ones are appended up to 40 per group; components merge by name the same way (same name — any case —
replaced, new appended, ≤ 30); the guidelines gain a `## From <reference title>` section with the reference's own
guidelines (or take them as they are when there are none yet). `changes`
counts `{added, replaced}` per token group and for `components`, plus `guidelines_added`. The admin reviews it in the editor and saves with the usual
`PUT /settings/design-system`. 409 when the reference has no extracted design yet or is archived.

**An oversized reference logo.** A reference's raster logo (PNG, JPEG or WebP) larger than 1 MB, the most the
company logo can be, is drawn smaller so that "Use this logo" can use it. For a website the capture does this while
it reads the page (`lambda/design_capture/raster_logo.py`); for a GitHub repository the settings worker hands the
logo's raw address to the capture worker (`design_logo_render`, kind `raster`; `lambda/design_capture/logo_job.py`),
as it does for an SVG logo. Either way the image is downloaded ONCE through the platform's address checks
(`shared.http_utils.fetch_public_url`: the SSRF guard on every hop, sockets pinned to the vetted address), at most
5 MB, and must be a PNG, JPEG or WebP by its bytes; the managed browser draws those downloaded bytes from a `data:`
URL in a fresh blank tab, so it never fetches the address itself. The result is a PNG preview marked rendered
(like a drawn SVG logo) that "Use this logo" copies. Every rendered logo fits the 1 MB cap: a PNG over it at
1,024 px is drawn again at 768, then 512 px (`lambda/design_capture/logo_render.py`). A logo that cannot be drawn
keeps its plain preview when it is at most 2 MB (shown in the reference, but over 1 MB "Use this logo" refuses it),
and a GitHub reference gets a note in its guidelines asking for a PNG under 1 MB. A logo over 5 MB, one in a private repository, or a logo over 1 MB of a reference read before 7.00.02 has no usable
preview: "Use this logo" answers a 400 that says what to do (upload it as the company logo, the browser makes it
smaller, or refresh the reference).

**Use this logo.** `POST …/references/{id}/logo` downloads the candidate server-side with the SSRF guard on the
URL and on every redirect hop (`shared/http_utils.fetch_public_url`: sockets pinned to the vetted address, no
https→http downgrade, no proxies), at most 2 MB downloaded and 1 MB kept (the company-logo cap, 400 above it with what
to do), PNG/JPEG/WebP decided by the file's bytes, and stores the FILE
(`company-context/design/logo_<12 hex>.<ext>`) — the design system itself is not changed. It answers
`{logo_id, logo_url}` (`logo_url` a short-lived signed GET); the editor shows that logo in the same draft "Use as
design system" fills ("it becomes the company logo when you save the design system"), and **Save design system**
sends `logo_id` with the usual `PUT /settings/design-system`, which makes it the company logo (400 when `logo_id`
is malformed or its file does not exist). Discard — the apply banner's **Discard** and the save row's **Discard changes** are one action — drops the whole draft, the drafted logo and the banner, and shows the saved logo again; the unused file is kept, like every upload.
400 with the reason when the address is unsafe, the file is too large or not an image; 409 when there is no
candidate. A **rendered** candidate (a website's SVG logo, above) is never downloaded: the route copies its stored
preview PNG (`s3:GetObject` on the preview key, checked again: a PNG by its bytes, ≤ 1 MB; 400 otherwise) to a new
`logo_<12 hex>.png`, same answer; **409** `Refresh the reference to read its logo again` when the preview is gone.

**One address, one reference.** `POST …/references` answers **409** naming the existing reference when the URL is
already among the non-archived references (any link kind; `shared/reference_urls.py` compares the scheme and host
case-insensitively and ignores a trailing dot, the default port, a trailing slash, the fragment and userinfo; the
query and the path's case count). Nothing is read a second time; use **Fetch again** on that reference. The add
form says the same while typing (`frontend/src/pages/Company/referenceUrl.ts`, with "Fetch again" on the existing
one) and explains an address the API would refuse beside the field (not https — naming the scheme typed, `ftp://`,
`http://`, as the API's 400 does — not a URL, no host, and for a live
website a user name / password or localhost), announced to screen readers; private addresses are refused by the
API once the name is resolved. Archiving says what is kept per kind: the file for an upload, the link and what was
read from it for a link.

Infrastructure: `voc-design-capture` runs as its own role — the managed-browser statements (Start/Stop on
`aws.browser.v1`, the stream connect on `*`), `bedrock:InvokeModel` on the model allowlist, aggregates `GetItem`
on the `SETTINGS#design_system` (and one workspace id's `WS#{ws}#SETTINGS#design_system`), `SETTINGS#model`,
`SETTINGS#model_default` and `SETTINGS#model_check` partitions and `UpdateItem` on the two design-system partitions
only (`dynamodb:LeadingKeys`), KMS for the table and bucket, `s3:PutObject` on
`company-context/design/logo_preview_*` (the logo preview: a downloaded raster candidate, or the PNG the
browser rendered from an SVG logo or from a raster logo over 1 MB, and the SVG's sanitised copy) and
`company-context/design/icons_*` (the copied icons), and the same two under one workspace id's
`ws/{ws}/company-context/design/`, only; a GetItem of a workspace's `META` status in voc-workspaces (a capture or
render for a workspace that is not active writes nothing); env `AGGREGATES_TABLE`, `WORKSPACES_TABLE`,
`RAW_DATA_BUCKET`; no S3 read, no delete, no secrets. Its second action, `design_logo_render` (a GitHub reference's
SVG logo, or its raster logo over 1 MB), uses the same grants. It is never retried (a retry opens another billed
session). The settings role may invoke it (`DESIGN_CAPTURE_FUNCTION`, by name: VocIngestionStack deploys before
VocApiStack).

## Getting the Figma and GitHub tokens

Administration → Sources → Integrations (`/admin/sources/integrations`, admins) carries the same steps in-page (a "Setup help"
disclosure per token, in every locale). Summary:

| Token | Needed for | Where to create it | Grant | Sent only to |
|---|---|---|---|---|
| Figma personal access token | every Figma reference | Figma → account menu (top left) → Settings → Security → Personal access tokens → Generate new token ([docs](https://developers.figma.com/docs/rest-api/personal-access-tokens/)) | the one scope `file_content:read` ([scopes](https://developers.figma.com/docs/rest-api/scopes/)) | `api.figma.com` |
| GitHub fine-grained personal access token | private repositories (public ones work anonymously, at GitHub's lower rate limit of 60 requests an hour — one repository read costs up to 21) | GitHub → profile picture → Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token ([docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)); [pre-filled form](https://github.com/settings/personal-access-tokens/new?name=VoC+design+system&description=Read-only+design+references+for+VoC&contents=read) | Only select repositories; Repository permissions → Contents: Read-only (Metadata read-only is automatic) | `api.github.com` |

There is no Test button: a token is exercised when a reference is fetched. Add a Figma file or GitHub repository
reference under Company → Design system and reload: **Ready** with a summary means the token works; **Failed**
shows the backend's reason under the reference (`… refused access` = wrong/expired/under-scoped token; `… could
not find it (or the token cannot see it)` = wrong link or no access; GitHub answers 404 for a private repository
the token was not granted). Fix it and click **Fetch again**. Both tokens act as the user who created them: set an
expiry, rotate before it lapses, and revoke at the provider if one leaks. The design-system GitHub token is
separate from the GitHub Issues data-source token ([github-issues.md](github-issues.md)); do not reuse one for
the other.
