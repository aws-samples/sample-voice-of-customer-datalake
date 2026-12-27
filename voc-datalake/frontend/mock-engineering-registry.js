// The Registry, the quality gates and the templates' source text (7.52.00; lambda/shared/
// agents_engineering_registry_routes.py, engineering/registry/{views,cards}.py), in their wire shape, for `npm run dev`.
// The roles, gate packs, briefs and sources are the repository's own orchestration bundle
// (voc-datalake/templates/orchestration/bundle.json), so the screens read real templates:
//   GET  /agents/engineering/registry?connection=          {month, connection, cards}: every role's card, then the made ones
//   GET  /agents/engineering/registry/<card>?connection=   {card, versions, events}; 404 for none
//   POST /agents/engineering/registry/cards                {from_skill, slug, purpose, title?, caps?} → 201 {card}
//   PUT  /agents/engineering/registry/<role>/model         7.58.00: {model} (null: the role's default) → {role, model_choice,
//                                                          updated_at, updated_by}; 400 for an id off its shape, or (a
//                                                          role on the native harness) one this deployment does not enable
// 7.58.00: each card says the model chosen for its role (`model_choice`, who and when; a card names none of its own) and
// the harness its role runs on here (`runs_on`: the builder on Kiro, the others native), and both reads name the Bedrock
// models the deployment grants and prices (`bedrock_enabled`: here one beyond the three named, for a native role's
// "Other model…" list).
//   GET  /agents/engineering/gates?connection=             the packs (steps with their messages and vacuous-pass rule),
//                                                          the briefs WITHOUT their text (gap N), the stops, the defaults
//   GET  /agents/engineering/gates/briefs/<id>             one brief with its text; 404 for none
//   GET  /agents/engineering/templates/<kind>/<id>/source  a SKILL.md, agent.yaml, flow YAML or brief (gap S)
//   GET  /agents/engineering/skill-library                 7.56.00: the library's skills WITHOUT their text
//   GET  /agents/engineering/skill-library/<name>          its SKILL.md; ?reference=references/<file>.md one of its
//                                                          references; 404 for none, 400 for a malformed name or file
// A card names the library skills its role uses (`skills`) when the tools it runs with include read_skill (a skill
// version from before 7.56.00 has none: []), and Learn's card (harness learn) always.
// The skill a role card runs: the shared fixer's v3 (as mock-engineering-skills.js holds it), else the template.
// MOCK_AGENTS_NON_ADMIN=1 makes the caller a non-admin: 403 on every route, as the server answers.
// Wired into mock-server.js by handleDomainModules, before the engineering runs' routes (which would read
// `registry`, `gates` and `templates` as a run id).
import { readFileSync } from 'node:fs';

const BUNDLE = JSON.parse(readFileSync(new URL('../templates/orchestration/bundle.json', import.meta.url), 'utf8'));
const isAdmin = () => process.env.MOCK_AGENTS_NON_ADMIN !== '1';
const CONNECTION = /^[a-z0-9][a-z0-9-]{0,62}$/;
const SLUG = /^[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?$/;
const CARD_ID = /^[a-z][a-z0-9-]{0,63}$/;
const GATE_ROLES = new Set(['gate-runner', 'final-go']);
const month = () => new Date().toISOString().slice(0, 7);
/** 7.58.00: the Bedrock models the deployment grants and prices, the roles it runs on Kiro, and each role's choice. */
const BEDROCK_ENABLED = ['global.anthropic.claude-haiku-5-5', 'global.anthropic.claude-opus-5', 'global.anthropic.claude-opus-5-5',
  'global.anthropic.claude-sonnet-5-5'];
/** (7.58.00) USD per Kiro credit here (`-c engineeringKiroCreditPrice`, its default): a Kiro role's billing note. */
const KIRO_CREDIT_PRICE = 0.04;
const KIRO_ROLES = new Set(['builder']);
const NAMED_MODELS = new Set(['auto', 'opus', 'sonnet', 'haiku', 'fable', 'sol', 'terra', 'luna']);
/** (7.607.00) The named choices on the native harness, and Kiro's own GPT 5.6 choices (model_choice.py BEDROCK_MODELS,
 *  KIRO_ONLY). */
const NATIVE_NAMED = { opus: 'global.anthropic.claude-opus-5-5', sonnet: 'global.anthropic.claude-sonnet-5-5',
  haiku: 'global.anthropic.claude-haiku-5-5', fable: 'global.anthropic.claude-fable-5-2' };
/** (7.614.00) Fable 5.2 is priced by default and runs only where the account's Bedrock data retention reads aws_review:
 *  the mode the deployment recorded, `inherit` here (an account never set), so the reads hold Fable back
 *  (`bedrock_refused`, with why, and `fable_retention_mode`, as the server's registry routes answer); `PUT
 *  /__mock/fable-retention {"mode": "aws_review"}` records another (inherit, default or aws_review, the modes it models;
 *  any other is a 400; aws_review: Fable enabled, none held), `GET` reads it. The readiness mock's `fable_retention` check reads it too (mock-engineering-setup.js). */
let recordedRetention = 'inherit';
export const fableRetentionMode = () => recordedRetention;
const RETENTION_ROUTE = '/__mock/fable-retention';
/** The modes the mock models: the two the resource sets to aws_review, and aws_review itself. */
const RETENTION_MODES = ['inherit', 'default', 'aws_review'];
/** model_choice.py REREAD_HOW and FABLE_RETENTION, word for word. */
export const REREAD_HOW = 'Run your usual full deploy (npm run deploy:infra with the same -c flags, not CDK_DEPLOY_CHANGED=1) '
  + 'with a new -c modelAgreementRetry=<value> (letters, digits, . _ -; e.g. 20261218); with the switch on, inherit or '
  + 'default is set to aws_review; add -c engineeringFableRetention=false to only read it.';
const fableRetention = (mode) => "Fable needs this account's Bedrock data retention set to aws_review (Agent orchestration → "
  + `Automations → Set up or Change setup… → Before it can run), or choose another model; recorded as ${mode} at the last `
  + `deploy. Changed since? ${REREAD_HOW}`;
const enabledModels = () => (recordedRetention === 'aws_review' ? [...BEDROCK_ENABLED, NATIVE_NAMED.fable] : BEDROCK_ENABLED);
/** The reads' model fields: what a native role may run, what is held back with why, the mode, and Kiro's credit price. */
const modelFields = () => ({
  bedrock_enabled: enabledModels(),
  bedrock_refused: recordedRetention === 'aws_review' ? {} : { [NATIVE_NAMED.fable]: fableRetention(recordedRetention) },
  fable_retention_mode: recordedRetention, kiro_credit_price_usd: KIRO_CREDIT_PRICE,
});
const KIRO_ONLY = { sol: 'gpt-5.6-sol', terra: 'gpt-5.6-terra', luna: 'gpt-5.6-luna' };
const MODEL_ID = /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$/;
const CHOICES = { fixer: { model_choice: 'opus', updated_at: new Date(Date.now() - 2 * 86_400_000).toISOString(), updated_by: 'admin-demo' } };
const roleModelFields = (role) => ({
  model_choice: CHOICES[role]?.model_choice ?? null, model_choice_updated_at: CHOICES[role]?.updated_at ?? null,
  model_choice_updated_by: CHOICES[role]?.updated_by ?? null, runs_on: KIRO_ROLES.has(role) ? 'kiro' : 'native',
});
const daysAgo = (n) => new Date(Date.now() - n * 86_400_000).toISOString();

// (7.615.00) The deployment's Kiro API key, write-only (shared/agents_engineering_kiro_routes.py):
//   GET    /agents/engineering/kiro        its state and the models its last listing named
//   PUT    /agents/engineering/kiro-key    {key} stores it (16-4096 printable characters, no space; else 400)
//   DELETE /agents/engineering/kiro-key    removes it and drops the listing
// The mock lists three models on a store, as a listing would: each role's Kiro pick follows (`kiroPick`); (8.00.00) one
// is a Fable model, which a Fable choice for a role on Kiro runs (`listedFable`): none before a key is stored and listed.
const KIRO_KEY = /^[!-~]{16,4096}$/u;
const MOCK_LISTED = ['claude-sonnet-5.5', 'claude-haiku-5.5', 'claude-fable-5.2'];
const KIRO = { set: false, last4: null, stored_at: null, stored_by: null, removed_at: null, removed_by: null,
  listed_at: null, models: [], unread: null, under_way: false };
const kiroState = () => ({ ...KIRO, models: [...KIRO.models] });
/** (8.00.00) A model id names Fable (engineering/runtime/harness/model_choice.py native_only's token match). */
const namesFable = (id) => id === 'fable' || /(?:^|[^a-z])fable(?:[^a-z]|$)/u.test(id.toLowerCase());
/** (8.00.00) The Fable model the mock's listing names (model_choice.py listed_fable), null for none. */
const listedFable = (choice = '') => (KIRO.models.includes(choice) && namesFable(choice)
  ? choice : KIRO.models.find(namesFable) ?? null);

/** Refresh models (slice D2b-2): the mock lists at once (the runtime takes minutes); 409 with no key stored. */
function refreshKiroModels() {
  if (!KIRO.set) return [409, { message: 'The models were not listed: no Kiro key is stored.' }];
  Object.assign(KIRO, { listed_at: new Date().toISOString(), models: [...MOCK_LISTED], unread: null });
  return [202, { listing: { status: 'started' } }];
}

function storeKiroKey(body) {
  if (!body || typeof body !== 'object' || Object.keys(body).join() !== 'key' || typeof body.key !== 'string'
    || !KIRO_KEY.test(body.key)) {
    return [400, { message: 'a Kiro API key is 16 to 4096 printable characters, with no space' }];
  }
  const at = new Date().toISOString();
  Object.assign(KIRO, { set: true, last4: body.key.slice(-4), stored_at: at, stored_by: 'admin-demo', removed_at: null,
    removed_by: null, listed_at: at, models: [...MOCK_LISTED] });
  return [200, kiroState()];
}

function removeKiroKey() {
  Object.assign(KIRO, { set: false, last4: null, stored_at: null, stored_by: null, removed_at: new Date().toISOString(),
    removed_by: 'admin-demo', listed_at: null, models: [] });
  return [200, kiroState()];
}

/** A role's Kiro main and backup under the mock's listing (engineering/kiro_models.py pick), null with no defaults. */
function kiroPick(template) {
  if (!template.kiro) return null;
  const order = [template.kiro.main, template.kiro.backup];
  const offered = order.filter((name) => KIRO.models.includes(name));
  return { defaults: { ...template.kiro }, main: offered[0] ?? null, backup: offered[1] ?? null,
    not_listed: order.filter((name) => !KIRO.models.includes(name)), on_kiro: offered.length > 0,
    listed_at: KIRO.listed_at, key_set: KIRO.set, fable: listedFable(), fable_models: KIRO.models.filter(namesFable) };
}

/** The skill a scope runs of a role (the fixer's shared v3 and storefront's v1; the template elsewhere). */
const HEADS = {
  '': { fixer: { version: 3, provenance: 'person', template_version: 1 } },
  storefront: { fixer: { version: 1, provenance: 'coach', template_version: 1 } },
};

/** The library skills a card of `template` running `tools` uses (views.py, cards.py). */
const skillsFor = (template, tools) => (tools.includes('read_skill') || template.harness === 'learn' ? [...(template.skills ?? [])] : []);

function skillOf(template, connection) {
  const head = HEADS[connection]?.[template.id] ?? (connection === '' ? undefined : HEADS['']?.[template.id]);
  if (!head) {
    return { source: 'template', label: template.label, connection: null, version: null, status: null, provenance: 'template',
      template_version: template.version, template_newer: false };
  }
  const scope = HEADS[connection]?.[template.id] ? connection : '';
  return { source: 'store', label: `${template.id}@${scope || 'shared'}/${head.version}`, connection: scope, version: head.version,
    status: 'accepted', provenance: head.provenance, template_version: head.template_version,
    template_newer: head.template_version < template.version };
}

function roleCard(template, connection) {
  const launchable = template.skill !== null && template.skill !== undefined;
  const skill = skillOf(template, connection);
  return {
    kind: 'role', id: template.id, base_role: template.id, title: template.id, purpose: template.purpose, launchable,
    template: { version: template.version, label: template.label, digest: template.digest },
    // (the card's effort as the template names it; the server also drops it where a model choice runs a model
    // outside the effort table, engineering/model_choices.py card_effort, which this mock does not copy)
    skill, model: template.model, effort: template.skill?.effort ?? null,
    tools: [...template.tools], skills: skillsFor(template, template.tools), harness: template.harness,
    broker_ops: [...template.broker_ops],
    pending_tools: [...template.pending_tools], gates: GATE_ROLES.has(template.id) ? { packs: BUNDLE.gates.packs.map((p) => p.id) } : null,
    inputs: template.inputs, outputs: template.outputs, caps: { ...template.caps }, trust: { ...template.trust }, evals: [...template.evals],
    scorecard: connection === '' ? null : { label: skill.label, runs: 6, pass_rate: 0.67, tasks_done: 4, tasks_failed: 2, needs_human: 1,
      cost_usd: 2.46, since: daysAgo(14), until: daysAgo(0) },
    spend: { month: month(), usd: template.id === 'fixer' ? 3.2 : 0, tokens_in: 0, tokens_out: 0, microvm_seconds: 0 },
    node: launchable ? { type: 'agent', data: { title: template.id, params: { role: template.id, skill_version: 'latest' } } } : null,
    ...roleModelFields(template.id),
    kiro: kiroPick(template),
  };
}

/** The cards an administrator made from a skill: each card's versions, oldest first. */
const MADE = {
  'fixer-careful': [madeRecord({ id: 'fixer-careful', version: 1, role: 'fixer', title: 'Careful fixer',
    purpose: 'The fixer on shared v3, held to fewer turns for small repositories.', skillVersion: 3, caps: { max_turns: 80 },
    by: 'admin-demo', at: daysAgo(4) })],
};

function madeRecord({ id, version, role, title, purpose, skillVersion, connection = '', caps = {}, by, at }) {
  const template = BUNDLE.agents.find((agent) => agent.id === role);
  return {
    schema: 'voc-registry-card/1', id, version, base_role: role, title, purpose,
    skill: { connection, version: skillVersion, label: `${role}@${connection || 'shared'}/${skillVersion}`, provenance: 'person', template_version: 1 },
    model: template.model, tools: [...template.tools], skills: skillsFor(template, template.tools), harness: template.harness,
    caps: { ...template.caps, ...caps },
    inputs: template.inputs, outputs: template.outputs, trust: { ...template.trust },
    template: { version: template.version, label: template.label, digest: template.digest }, created_by: by, created_at: at,
  };
}

const cardView = (record) => ({ kind: 'card', ...record, node: { type: 'agent', data: { title: record.title, params: {
  role: record.base_role, skill_version: `v${record.skill.version}`, model: record.model, card: `${record.id}@v${record.version}` } } },
  ...roleModelFields(record.base_role) });

function registry(connection) {
  const cards = BUNDLE.agents.map((template) => roleCard(template, connection));
  return [200, { month: month(), connection, ...modelFields(),
    cards: [...cards, ...Object.values(MADE).map((versions) => cardView(versions.at(-1)))] }];
}

function card(id, connection) {
  const template = BUNDLE.agents.find((agent) => agent.id === id);
  if (template) return [200, { card: roleCard(template, connection), versions: [], events: [], ...modelFields() }];
  const versions = MADE[id];
  if (!versions) return [404, { error: `the Registry has no card ${id.slice(0, 64)}` }];
  return [200, { card: cardView(versions.at(-1)), versions: [...versions].reverse().map(cardView), ...modelFields(),
    events: [...versions].reverse().map((record) => ({ version: record.version, event: 'created', by: record.created_by, at: record.created_at })) }];
}

function create(body) {
  const skill = body.from_skill;
  const template = BUNDLE.agents.find((agent) => agent.id === skill?.role && agent.skill);
  if (!skill || !template) return [400, { error: 'the body is {from_skill: {role, connection?, version}, slug, purpose, title?, model?, caps?, expected_version?}' }];
  if (typeof body.slug !== 'string' || !SLUG.test(body.slug)) return [400, { error: 'slug is 1 to 40 lowercase letters, digits and dashes (not at either end)' }];
  const purpose = typeof body.purpose === 'string' ? body.purpose.trim() : '';
  if (purpose === '' || purpose.length > 300) return [400, { error: 'purpose is 1 to 300 characters of plain text' }];
  const head = HEADS[skill.connection ?? '']?.[skill.role];
  if (!head || head.version !== skill.version) return [404, { error: `no accepted version ${skill.version} of the ${skill.role} skill in that scope` }];
  const id = `${skill.role}-${body.slug}`;
  const versions = MADE[id];
  if (versions && body.expected_version !== versions.at(-1).version) {
    return [409, { error: 'a card with that id exists: name the version you read (expected_version) to make its next version, or pick another slug' }];
  }
  for (const [name, value] of Object.entries(body.caps ?? {})) {
    if (!(name in template.caps) || typeof value !== 'number' || value <= 0 || value > template.caps[name]) {
      return [400, { error: `caps.${name} is above 0 and at most the template's ${template.caps[name] ?? '(none)'}` }];
    }
  }
  const record = madeRecord({ id, version: (versions?.length ?? 0) + 1, role: skill.role, title: (body.title ?? '').trim() || id, purpose,
    skillVersion: skill.version, connection: skill.connection ?? '', caps: body.caps ?? {}, by: 'admin-demo', at: new Date().toISOString() });
  MADE[id] = [...(versions ?? []), record];
  return [201, { card: cardView(record) }];
}

/** Why a native role's `choice` is refused here, or null: (7.614.00) Fable while the retention holds it, in its
 *  sentence; any other model this deployment does not enable. */
function notEnabled(choice) {
  const native = NATIVE_NAMED[choice] ?? (NAMED_MODELS.has(choice) ? null : choice);
  if (native === null || enabledModels().includes(native)) return null;
  if (native === NATIVE_NAMED.fable) return fableRetention(recordedRetention);
  return `${native} isn't enabled in this deployment. An admin adds it with -c engineeringModelPrices (docs/deployment.md).`;
}

/** 7.58.00: a launchable role's model choice for the deployment (null: back to its default), checked as the server does. */
function setModel(role, body) {
  const template = BUNDLE.agents.find((agent) => agent.id === role && agent.skill);
  if (!template) return [404, { error: `no launchable role ${role.slice(0, 64)}` }];
  const model = body?.model;
  if (body === null || typeof body !== 'object' || Object.keys(body).some((key) => key !== 'model') || (model !== null && typeof model !== 'string')) {
    return [400, { error: 'the body is {model: <a model choice> | null}' }];
  }
  const choice = typeof model === 'string' ? model.trim() : null;
  if (choice !== null && (!MODEL_ID.test(choice) || choice.includes('//'))) {
    return [400, { error: 'model is auto, opus, sonnet, haiku, fable, sol, terra, luna or a model id (a letter or digit, then letters, digits and ._:/-, at most 128)' }];
  }
  if (choice !== null && KIRO_ROLES.has(role) && namesFable(choice) && listedFable(choice) === null) {
    return [400, { error: `${choice} names Fable, which a role on Kiro runs as the Fable model its Kiro key's listing names, and this key's models list none (or have not been listed yet): refresh them on the Kiro CLI card (Administration → Engineering agents → Kiro CLI → Refresh models) once the key offers a Fable model, or choose another model.` }];
  }
  if (choice !== null && !KIRO_ROLES.has(role) && choice in KIRO_ONLY) {
    return [400, { error: `${choice} is a Kiro model (${KIRO_ONLY[choice]}): it runs only for a role on the Kiro harness (-c engineeringHarness, docs/deployment.md).` }];
  }
  const refused = choice === null || KIRO_ROLES.has(role) ? null : notEnabled(choice);
  if (refused !== null) return [400, { error: refused }];
  const at = new Date().toISOString();
  if (choice === null) delete CHOICES[role];
  else CHOICES[role] = { model_choice: choice, updated_at: at, updated_by: 'admin-demo' };
  return [200, { role, model_choice: choice, updated_at: at, updated_by: 'admin-demo' }];
}

/** A step's vacuous-pass rule in words (views.py looked_at_nothing). */
function lookedAtNothing(step) {
  const rules = [];
  if (step.empty_exit_codes.length > 0) rules.push(`an exit ${step.empty_exit_codes.join(', ')} says it found nothing to check, and fails`);
  if (step.expect_output) rules.push(`its output must show that it checked something (it matches ${step.expect_output}), else it fails`);
  return rules.join('; ') || null;
}

const STOPS = [
  { code: 'check_failed', decision: 'loop_exhausted', text: 'A check failed, and the fixes did not make it pass' },
  { code: 'looked_at_nothing', decision: 'verification', text: 'The gate looked at nothing: no check covers the repository, or a check found nothing to check' },
  { code: 'own_gate_changed', decision: 'verification', text: `The change touches the repository's own gate (${BUNDLE.gates.own_gate.file})` },
  { code: 'review_blocked', decision: 'no_fail_path', text: 'A review blocked it: the final go said NO-GO' },
  { code: 'rounds_used_up', decision: 'loop_exhausted', text: 'Blocking findings were left after the last round' },
];
/** The tools' versions storefront's newest gate record holds (with `?connection=storefront`). */
const RECORDED = { python: { ruff: '0.7.2', pytest: '8.4.2' } };

function gates(connection) {
  const packs = BUNDLE.gates.packs.map((pack) => ({
    ...pack,
    steps: pack.steps.map((step) => ({ ...step, messages: [{ status: 'fail', reason: 'the check exited <code>' }], looked_at_nothing: lookedAtNothing(step) })),
    recorded: connection === 'storefront' && RECORDED[pack.id] ? { tool_versions: RECORDED[pack.id], run_id: 'RUN-SAMPLE', at: daysAgo(1) } : null,
  }));
  return [200, {
    packs, aliases: BUNDLE.gates.aliases, own_gate: BUNDLE.gates.own_gate,
    briefs: BUNDLE.gates.briefs.map(({ id, path, packs: briefPacks, digest, bytes }) => ({ id, path, packs: briefPacks, digest, bytes })),
    runners: [...GATE_ROLES].sort(), defaults: { runner: 'gate-runner@latest', final_go: 'final-go@latest' },
    stops: STOPS.map((stop) => ({ ...stop, text_key: `gates.stops.${stop.code}`, actions: ['retry', 'stop'] })),
    connection: connection || null,
  }];
}

function brief(id) {
  const found = BUNDLE.gates.briefs.find((entry) => entry.id === id);
  if (!found) return [404, { error: `no gate brief ${id.slice(0, 64)}` }];
  const { path, packs, digest, bytes, text } = found;
  return [200, { id, path, packs, digest, bytes, text }];
}

const SOURCE_KINDS = ['skill', 'card', 'flow', 'brief'];
function source(kind, id) {
  if (!SOURCE_KINDS.includes(kind)) return [400, { error: `kind is one of ${SOURCE_KINDS.join(', ')}` }];
  if (kind === 'brief') {
    const found = BUNDLE.gates.briefs.find((entry) => entry.id === id);
    return found ? [200, { kind, id, path: found.path, text: found.text, digest: found.digest, template_version: null }]
      : [404, { error: `no brief template ${id.slice(0, 64)}` }];
  }
  const found = BUNDLE.sources.find((entry) => entry.kind === kind && entry.id === id);
  return found ? [200, { ...found }] : [404, { error: `no ${kind} template ${id.slice(0, 64)}` }];
}

/** The library skills (7.56.00), as the bundle compiles them (none in a bundle from before). */
const LIBRARY = BUNDLE.library ?? [];
const SKILL_NAME = /^[a-z][a-z0-9-]{1,40}$/;
const REFERENCE = /^references\/[A-Za-z0-9][A-Za-z0-9_.-]{0,80}\.md$/;

function library() {
  return [200, { skills: LIBRARY.map(({ name, description, source: from, license, adapted, path, digest, bytes, roles, references }) => ({
    name, description, source: from, license, adapted, path, digest, bytes, roles: [...roles],
    references: references.map((file) => ({ path: file.path, digest: file.digest, bytes: file.bytes })),
  })) }];
}

function libraryFile(name, reference) {
  if (!SKILL_NAME.test(name)) return [400, { error: 'a library skill is named by 2 to 41 lowercase letters, digits and dashes' }];
  if (reference !== null && !REFERENCE.test(reference)) return [400, { error: 'reference is one of the skill\'s references/<file>.md' }];
  const skill = LIBRARY.find((entry) => entry.name === name);
  if (!skill) return [404, { error: `the library has no skill ${name}` }];
  if (reference === null) return [200, { name, reference: null, path: skill.path, text: skill.text, digest: skill.digest, bytes: skill.bytes }];
  const file = skill.references.find((entry) => entry.path === reference);
  if (!file) return [404, { error: `the skill ${name} has no ${reference}` }];
  return [200, { name, reference, path: `skills/${name}/${reference}`, text: file.text, digest: file.digest, bytes: file.bytes }];
}

const REGISTRY_PATH = /^\/agents\/engineering\/registry$/;
const CARD_PATH = /^\/agents\/engineering\/registry\/([^/]+)$/;
const GATES_PATH = /^\/agents\/engineering\/gates$/;
const BRIEF_PATH = /^\/agents\/engineering\/gates\/briefs\/([^/]+)$/;
const SOURCE_PATH = /^\/agents\/engineering\/templates\/([^/]+)\/([^/]+)\/source$/;
const LIBRARY_PATH = /^\/agents\/engineering\/skill-library$/;
const LIBRARY_FILE_PATH = /^\/agents\/engineering\/skill-library\/([^/]+)$/;

/** The GET routes: the answer for the path (null: not this module's). */
function read(path, connection, params) {
  if (REGISTRY_PATH.test(path)) return registry(connection);
  if (LIBRARY_PATH.test(path)) return library();
  const fileMatch = LIBRARY_FILE_PATH.exec(path);
  if (fileMatch) return libraryFile(decodeURIComponent(fileMatch[1]), params.get('reference'));
  if (GATES_PATH.test(path)) return gates(connection);
  const briefMatch = BRIEF_PATH.exec(path);
  if (briefMatch) return brief(decodeURIComponent(briefMatch[1]));
  const sourceMatch = SOURCE_PATH.exec(path);
  if (sourceMatch) return source(decodeURIComponent(sourceMatch[1]), decodeURIComponent(sourceMatch[2]));
  const cardMatch = CARD_PATH.exec(path);
  if (cardMatch) {
    const id = decodeURIComponent(cardMatch[1]);
    return CARD_ID.test(id) ? card(id, connection) : [404, { error: 'the Registry has no such card' }];
  }
  return null;
}

const MODEL_PATH = /^\/agents\/engineering\/registry\/([^/]+)\/model$/;

/** (7.616.00) "Use Fable for the judgement seats": off by default; every seat is native in the mock, so, as the API
 *  (engineering/judgement_fable.py), each runs Fable where the recorded retention mode is aws_review, else says why. */
const JUDGEMENT_SEATS = ['commit-reviewer', 'coordinator', 'final-go', 'hunter', 'plan-reviewer', 'pr-reviewer'];
const JUDGEMENT = { on: false, by: null, at: null };
const judgementState = () => ({
  ...JUDGEMENT,
  seats: Object.fromEntries(JUDGEMENT_SEATS.map((seat) => [seat, recordedRetention === 'aws_review'
    ? { applies: true, model: 'fable', reason: null }
    : { applies: false, model: null, reason: fableRetention(recordedRetention) }])),
});

function handleJudgementRoute(req, res, path, send, shared) {
  if (path !== '/agents/engineering/judgement-fable') return false;
  if (!['GET', 'PUT'].includes(req.method)) send(405, { message: 'Method not allowed' });
  else if (!isAdmin()) send(403, { message: 'Admin access required' });
  else if (req.method === 'GET') send(200, judgementState());
  else {
    shared.collectJson(req, res, (body) => {
      if (!body || Object.keys(body).join() !== 'on' || typeof body.on !== 'boolean') {
        send(400, { message: 'the body is {on: true | false}' });
        return;
      }
      Object.assign(JUDGEMENT, { on: body.on, by: 'admin-demo', at: new Date().toISOString() });
      send(200, judgementState());
    });
  }
  return true;
}

/** The Kiro key's routes and the methods each takes. */
const KIRO_ROUTES = {
  '/agents/engineering/kiro': ['GET'],
  '/agents/engineering/kiro-key': ['PUT', 'DELETE'],
  '/agents/engineering/kiro/refresh': ['POST'],
};

/** The Kiro key's routes (7.615.00; Refresh models, slice D2b-2); false for any other path. */
function handleKiroRoutes(req, res, path, send, shared) {
  if (!Object.hasOwn(KIRO_ROUTES, path)) return false;
  const allowed = KIRO_ROUTES[path];
  if (!allowed.includes(req.method)) send(405, { message: 'Method not allowed' });
  else if (!isAdmin()) send(403, { message: 'Admin access required' });
  else if (req.method === 'GET') send(200, kiroState());
  else if (req.method === 'POST') send(...refreshKiroModels());
  else if (req.method === 'DELETE') send(...removeKiroKey());
  else shared.collectJson(req, res, (body) => send(...storeKiroKey(body)));
  return true;
}

/** (7.614.00) GET|PUT /__mock/fable-retention: read or record the account's data retention mode (the module header). */
function retentionControl(req, res, send, shared) {
  if (req.method === 'GET') send(200, { mode: recordedRetention });
  else if (req.method !== 'PUT') send(405, { message: 'Method not allowed' });
  else {
    shared.collectJson(req, res, (body) => {
      if (!RETENTION_MODES.includes(body?.mode)) send(400, { error: `the body is {mode: ${RETENTION_MODES.join(' | ')}}` });
      else {
        recordedRetention = body.mode;
        send(200, { mode: recordedRetention });
      }
    });
  }
}

export function handleEngineeringRegistryRoutes(req, res, url, send, shared) {
  const path = url.pathname;
  if (path === RETENTION_ROUTE) {
    retentionControl(req, res, send, shared);
    return true;
  }
  if (handleKiroRoutes(req, res, path, send, shared) || handleJudgementRoute(req, res, path, send, shared)) return true;
  const modelMatch = MODEL_PATH.exec(path);
  if (modelMatch) {
    if (req.method !== 'PUT') send(405, { message: 'Method not allowed' });
    else if (!isAdmin()) send(403, { message: 'Admin access required' });
    else shared.collectJson(req, res, (body) => send(...setModel(decodeURIComponent(modelMatch[1]), body ?? null)));
    return true;
  }
  const creating = path === '/agents/engineering/registry/cards';
  const known = creating || [REGISTRY_PATH, CARD_PATH, GATES_PATH, BRIEF_PATH, SOURCE_PATH, LIBRARY_PATH, LIBRARY_FILE_PATH]
    .some((pattern) => pattern.test(path));
  if (!known) return false;
  const connection = url.searchParams.get('connection') ?? '';
  if (req.method !== (creating ? 'POST' : 'GET')) send(405, { message: 'Method not allowed' });
  else if (!isAdmin()) send(403, { message: 'Admin access required' });
  else if (connection !== '' && !CONNECTION.test(connection)) send(400, { error: 'connection is a connection id, or empty for the shared skills' });
  else if (creating) shared.collectJson(req, res, (body) => send(...create(body ?? {})));
  else send(...read(path, connection, url.searchParams));
  return true;
}
