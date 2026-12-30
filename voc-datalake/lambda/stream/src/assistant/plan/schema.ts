/**
 * Plan mode — the `voc-plan/1` wire format (docs/assistant-plan-mode.md → "Plan format").
 *
 * A plan is a small DAG of steps. Each step runs with exactly ONE pack's tools:
 *   - `write`: one write tool with declared arguments;
 *   - `wait`:  polls a background job (`source_run`, `project_job`, `scraper_run`, `agent_run`);
 *   - `think`: a read-only agent with the pack's server tools and a brief; with `choose_from`, a choosing step
 *     that picks one of 2-8 approved candidates (choice-rules.ts), its outputs their own text.
 *
 * Argument values are literals, references `{{<step>.<output>}}` to an earlier
 * step's recorded output, or `{{free}}` (a FREE_TEXT_FIELDS field the runner lets
 * the model write at run time). The zod schemas here pin the SHAPE; the
 * cross-step rules (limits, DAG, references, packs, admin gating, literals) are
 * `validate.ts`.
 *
 * The SPA imports this module through `@stream` (browser-safe: zod and the
 * contract only), and `lambda/shared/plan_contract.json` is
 * generated from these constants for the Python validator (`contract-json.ts`).
 */
import { z } from 'zod';
import { CLIENT_TOOLS, PLAN_TOOL_NAMES, TOOL_PACKS, type ToolPack } from '../contract.js';

export const PLAN_SCHEMA = 'voc-plan/1';

export const PLAN_LIMITS = {
  steps: 20,
  writes: 12,
  /** 7 since 8.00.00 (6 before): the one-plan recipe's PRD step waits for its job too. */
  waits: 7,
  thinks: 4,
  /** An unapproved (proposed) plan expires after this. */
  approvalTtlMinutes: 30,
  /** An approved plan that has not started expires after this. */
  startTtlHours: 24,
  /** Model calls per plan (planner excluded). */
  modelCalls: 60,
  /**
   * Background jobs a plan may start: its write steps of a JOB_TOOLS tool. 7 since 8.00.00 (6 before), so the
   * import → personas → PR/FAQ → PRD → prototype plan leaves out no methodology step (TENETS.md tenet 2 outranks the cap).
   */
  jobs: 7,
} as const;

/**
 * The write tools that start a background job (an import, a scraper or agent run, research, a generation or merge
 * job): a plan holds at most PLAN_LIMITS.jobs of them. The validators refuse a plan with more before it is approved,
 * and the conductor (agents/conductor/plan_state.py, from plan_contract.json) refuses one more start at run time.
 */
export const JOB_TOOLS = [
  'run_source', 'run_scraper', 'run_agent', 'start_research', 'generate_personas', 'generate_document', 'build_prototype',
  'merge_documents',
] as const;

/** Text and list bounds of the format itself (tool arguments keep their own tool's bounds). */
export const PLAN_FIELD_LIMITS = {
  goalChars: 500,
  titleChars: 120,
  briefChars: 2000,
  afterItems: 20,
  producesItems: 8,
  argKeyChars: 64,
  /** Canonical JSON of the whole plan (one DynamoDB item with room for status). */
  planJsonChars: 64_000,
  waitTimeoutMinutesMax: 1440,
  /** A choosing step's candidates (each the text of one field: the tools' own bounds, as no literal check sees a
   * value a reference fills). */
  candidatesMin: 2,
  candidatesMax: 8,
  featureIdeaChars: 4000,
  customInstructionsChars: 2000,
} as const;

/** `pl_<12 hex>`; cannot collide with agent ids (`ag_…`). */
export const PLAN_ID_RE = /^pl_[0-9a-f]{12}$/;
export const STEP_ID_RE = /^s\d{1,3}$/;
export const OUTPUT_NAME_RE = /^[a-z_]{1,32}$/;
/** `{{s2.execution_id}}` — group 1 is the step id, group 2 the output name. */
export const REFERENCE_RE = /^\{\{(s\d{1,3})\.([a-z_]{1,32})\}\}$/;
export const FREE_PLACEHOLDER = '{{free}}';
/** A literal id inside a `wait` (the charset of `idSchema`: no `/`, `?`, `#`, `%`), or a reference. */
export const WAIT_VALUE_RE = /^(?:[\w.:-]{1,128}|\{\{s\d{1,3}\.[a-z_]{1,32}\}\})$/;
export const SOURCE_ID_RE = /^[a-z0-9_]{1,64}$/;
/** A choosing step's candidate id (`refunds`, `option_2`). */
export const CANDIDATE_ID_RE = /^[a-z0-9_]{1,32}$/;

/** The only write fields a choosing step's text may fill, each from the output of the same name: the generation
 * scopes, which are otherwise literal only. */
export const CHOICE_FIELDS: Readonly<Record<string, readonly string[]>> = {
  generate_document: ['feature_idea'],
  generate_personas: ['custom_instructions'],
};
/** What a choosing step may produce: the chosen id, the chosen candidate's texts, and the model's reason. */
export const CHOICE_OUTPUTS = ['choice', 'feature_idea', 'custom_instructions', 'reason'] as const;

export const PLAN_STEP_KINDS = ['write', 'wait', 'think'] as const;
export const PLAN_WAIT_KINDS = ['source_run', 'project_job', 'scraper_run', 'agent_run'] as const;

export const PLAN_STEP_STATUSES = [
  'pending', 'running', 'waiting', 'done', 'failed', 'skipped', 'needs_approval', 'cancelled',
] as const;

export const PLAN_STATUSES = [
  'awaiting_approval', 'approved', 'running', 'completed', 'completed_with_errors', 'failed', 'cancelled', 'expired',
] as const;

/**
 * Always an approval card at run time, even when the plan lists them; the plan
 * card marks them "will ask again". (The user-administration tools and
 * `save_brand_settings` were here too; they are now CARD_ONLY_WRITE_TOOLS —
 * never a plan step at all.)
 */
export const NEVER_PREAPPROVABLE_TOOLS = ['delete_document', 'forget_memory', 'merge_memories'] as const;

/**
 * Client tools that steer plans themselves and are therefore never a step of
 * one: `propose_plan` (its args ARE a plan; approving it is the plan approval)
 * and `cancel_plan`.
 */
export const PLAN_CONTROL_TOOLS = ['propose_plan', 'cancel_plan'] as const;

/**
 * Writes that only an approval card in the bubble can run, so a plan may not
 * name them: their SPA executors re-check state the card showed (the brand
 * settings merge base, the stored user record, the signed-in admin's own
 * account) and `update_user` / `create_users` are several requests applied in
 * order. `import_reviews` carries the rows the user pasted or attached in this
 * chat (up to 500, too large for a plan step and never pre-approvable unseen),
 * and its executor derives the de-duplication ids. `save_radar_brands` and
 * `run_radar_scan` write to the Radar API, which the plan-step runner only reads
 * (think steps' `get_radar`, 8.00.00); the brand list card also re-checks the
 * list it diffed against. `create_participant_list` and `add_participants` write to the
 * engagement API, which voc-plan-step only reads (`list_participant_lists`), and
 * `add_participants` carries up to 200 people from this chat (owner rule: bulk entry is
 * one approval card the user reads row by row). `draft_prototype_revision` makes a draft for
 * the person on the prototype's page, who previews and applies it there (docs/prototype-builder.md,
 * part 2: drafts are for people, agents revise directly). `set_prototype_walkthrough` writes the steps the
 * card previews to the user, against the version they are looking at (part 1). `propose_knowledge_refresh` starts an
 * engineering run, which only an administrator's Approve on its own card may do (owner decision: never pre-approved,
 * never started by a plan), and its executor re-checks the Understand flow the card showed. `save_categories` saves
 * the categories as the person edited them on its card, against the stored ones the card read (docs/categories.md).
 * `draft_feedback_form` creates the form the person edited on its card, Off (docs/feedback-forms.md, "AI drafts").
 * `restore_document_version` and `update_prototype_pin` (8.00.00) act on what a person made (an earlier version, a
 * tester's pin), a decision for the person on each one.
 * They stay ordinary chat writes.
 */
export const CARD_ONLY_WRITE_TOOLS = [
  'save_brand_settings', 'create_user', 'create_users', 'update_user', 'set_user_access', 'import_reviews',
  'save_radar_brands', 'run_radar_scan', 'create_participant_list', 'add_participants', 'draft_prototype_revision',
  'set_prototype_walkthrough', 'propose_knowledge_refresh', 'save_categories', 'draft_feedback_form',
  'restore_document_version', 'update_prototype_pin',
] as const;
const NOT_A_PLAN_WRITE: ReadonlySet<string> = new Set([...PLAN_CONTROL_TOOLS, ...CARD_ONLY_WRITE_TOOLS]);

/**
 * The write tools a step of each pack may name: the pack's CLIENT_TOOLS plus any
 * plan-mode client tool `PLAN_TOOL_NAMES` names before it is built (none today: its
 * lists are empty), without PLAN_CONTROL_TOOLS and CARD_ONLY_WRITE_TOOLS.
 */
export function planWriteTools(pack: ToolPack): readonly string[] {
  const planned: Partial<Record<ToolPack, readonly string[]>> = PLAN_TOOL_NAMES.client;
  return [...new Set([...CLIENT_TOOLS[pack], ...(planned[pack] ?? [])])].filter((tool) => !NOT_A_PLAN_WRITE.has(tool));
}


/**
 * Per write tool, the argument paths (dot-separated object keys, no array
 * indices) that may hold `{{free}}`: genuine prose the user reads, never an id,
 * target, role, source, scope, enum or flag. Read from each tool's own zod
 * schema in `tools/client/*.ts`.
 *
 * Deliberately NOT listed, though they hold text: memory statements
 * (`remember`, `update_company_memory`) and company/design context, agent and
 * workflow instructions — they feed every later prompt, so text an agent read
 * must not become them unseen; feedback-form copy — it is published on
 * customers' sites; `product_name` — it names the product; the generation
 * instructions of a job (`generate_document.feature_idea`,
 * `generate_personas.custom_instructions`, `merge_documents.instructions`) —
 * they decide what the job writes about and from which feedback, so the user
 * approves them as literals on the plan card. `build_prototype`
 * is listed by the body fields of `POST /projects/{id}/build-prototype`, which
 * its tool keeps (`tools/client/plan-writes.ts`).
 */
export const FREE_TEXT_FIELDS: Readonly<Record<string, readonly string[]>> = {
  create_project: ['description'],
  update_project: ['description'],
  create_document: ['title', 'content'],
  update_document: ['title', 'content', 'change_summary'],
  add_persona_note: ['text'],
  update_persona: [
    'updates.tagline',
    'updates.identity.bio',
    'updates.goals_motivations.primary_goal',
    'updates.goals_motivations.success_definition',
    'updates.pain_points.emotional_impact',
    'updates.scenario.title',
    'updates.scenario.narrative',
    'updates.scenario.trigger',
    'updates.scenario.outcome',
  ],
  update_product_context: [
    'updates.one_liner',
    'updates.product_summary',
    'updates.target_users',
    'updates.problem_solved',
    'updates.key_features',
    'updates.differentiators',
    'updates.known_limitations',
    'updates.non_goals',
    'updates.success_metrics',
    'updates.free_form_notes',
  ],
  start_research: ['question', 'title'],
  generate_document: ['title'],
  merge_documents: ['title'],
  build_prototype: ['title', 'feedback'],
};

// ── Shape ──────────────────────────────────────────────────────────────────

const stepId = z.string().regex(STEP_ID_RE, 'must be s<digits>');
const outputName = z.string().regex(OUTPUT_NAME_RE, 'must be 1-32 of a-z and _');
/**
 * What a step title too long or empty is refused with: the field, the limit and the title's own length, so the model
 * fixes it in one retry (the 8.00.00 live run: the first propose_plan of 3 of 3 conversations failed on a title over
 * the limit, with zod's bare "Too big"). The limit is also in propose_plan's step schema and in the plan rules.
 */
export function titleLimitMessage(length: number): string {
  return `the step title must be 1-${PLAN_FIELD_LIMITS.titleChars} characters (it has ${length}): `
    + 'shorten it to a short label; put details in the brief or the arguments';
}
const lengthOf = (input: unknown) => (typeof input === 'string' ? input.length : 0);
const title = z.string().trim()
  .min(1, { error: (issue) => titleLimitMessage(lengthOf(issue.input)) })
  .max(PLAN_FIELD_LIMITS.titleChars, { error: (issue) => titleLimitMessage(lengthOf(issue.input)) });
/** A literal id or a `{{step.output}}` reference (never `{{free}}`). */
const waitRef = z.string().regex(WAIT_VALUE_RE, 'must be an id or a {{step.output}} reference');
const timeoutMinutes = z.number().int().min(1).max(PLAN_FIELD_LIMITS.waitTimeoutMinutesMax).optional();

const stepBase = {
  id: stepId,
  pack: z.enum(TOOL_PACKS),
  title,
  after: z.array(stepId).max(PLAN_FIELD_LIMITS.afterItems).optional(),
  produces: z.array(outputName).max(PLAN_FIELD_LIMITS.producesItems).optional(),
};

const planWaitSchema = z.discriminatedUnion('for', [
  z.strictObject({
    for: z.literal('source_run'),
    source: z.string().regex(SOURCE_ID_RE, 'must be a source id'),
    execution_id: waitRef,
    timeout_minutes: timeoutMinutes,
  }),
  z.strictObject({ for: z.literal('project_job'), project_id: waitRef, job_id: waitRef, timeout_minutes: timeoutMinutes }),
  z.strictObject({ for: z.literal('scraper_run'), scraper_id: waitRef, execution_id: waitRef, timeout_minutes: timeoutMinutes }),
  // The run a run_agent step of the plan started (wait-rules.ts): AGENT#{agent_id} / RUN#{run_id}, the deployment's.
  z.strictObject({ for: z.literal('agent_run'), agent_id: waitRef, run_id: waitRef, timeout_minutes: timeoutMinutes }),
]);

/** One approved candidate of a choosing step: an id and the text of at least one of the CHOICE_FIELDS fields. */
const candidateSchema = z.strictObject({
  id: z.string().regex(CANDIDATE_ID_RE, 'must be 1-32 of a-z, 0-9 and _'),
  feature_idea: z.string().trim().min(1).max(PLAN_FIELD_LIMITS.featureIdeaChars).optional(),
  custom_instructions: z.string().trim().min(1).max(PLAN_FIELD_LIMITS.customInstructionsChars).optional(),
}).refine((candidate) => candidate.feature_idea !== undefined || candidate.custom_instructions !== undefined,
  'must carry a feature_idea or custom_instructions');

const planStepSchema = z.discriminatedUnion('kind', [
  z.strictObject({
    ...stepBase,
    kind: z.literal('write'),
    write: z.strictObject({
      tool: z.string().min(1).max(64),
      args: z.record(z.string().min(1).max(PLAN_FIELD_LIMITS.argKeyChars), z.unknown()),
    }),
  }),
  z.strictObject({ ...stepBase, kind: z.literal('wait'), wait: planWaitSchema }),
  z.strictObject({
    ...stepBase,
    kind: z.literal('think'),
    think: z.strictObject({
      brief: z.string().trim().min(1).max(PLAN_FIELD_LIMITS.briefChars),
      choose_from: z.array(candidateSchema).min(PLAN_FIELD_LIMITS.candidatesMin).max(PLAN_FIELD_LIMITS.candidatesMax).optional(),
    }),
  }),
]);

export const planSchema = z.strictObject({
  schema: z.literal(PLAN_SCHEMA),
  goal: z.string().trim().min(1).max(PLAN_FIELD_LIMITS.goalChars),
  steps: z.array(planStepSchema).min(1).max(PLAN_LIMITS.steps),
});

export type VocPlan = z.infer<typeof planSchema>;
export type PlanStep = z.infer<typeof planStepSchema>;

