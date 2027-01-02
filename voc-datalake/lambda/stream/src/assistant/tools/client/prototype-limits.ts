/**
 * The bounds of the prototype tools, declared once: `draft_prototype_revision` (prototype-draft.ts) and
 * `set_prototype_walkthrough` (prototype-walkthrough.ts) hold their arguments to them, and the SPA's approval
 * cards and walkthrough editor import them through `@stream` (frontend/src/assistant/approvals/prototypeSchemas.ts,
 * frontend/src/api/prototypeWalkthroughSchema.ts), so a card never admits what the route then refuses.
 * Pure (no imports): it runs in the browser bundle (eslint `browser-safe` block).
 */

/** The drafts route's bounds (shared/prototype_drafts.py MAX_INSTRUCTION_CHARS, prototype_pins.py MAX_BATCH_PINS). */
export const MAX_DRAFT_INSTRUCTION_CHARS = 2000;
export const MAX_DRAFT_PINS = 50;

/** The walkthrough route's bounds (shared/prototype_walkthrough.py). */
export const WALKTHROUGH_LIMITS = { steps: 10, titleChars: 80, bodyChars: 280, selectorChars: 512, routeChars: 300 } as const;
