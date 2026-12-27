// An admin's lift of a person's refusal to the engineering agents' memory (8.00.00), in the wire shape of
// lambda/shared/erasure_lift.py and settings_handler.py `lift_agent_memory_refusal_route`:
//
//   POST /settings/erasure/agent-memory-lift  {email, reason}  → {success, lift: {tombstone_sk, tombstone_at,
//        lifted_by, lifted_at, reason, person_hash}}; 400 for a bad address or a reason the legal basis's rules refuse
//        (mock-legal-basis.js), 404 for an address no refusal of the scope names (X-Workspace-Id: that workspace's
//        own refusals only), 409 `already_lifted`.
//
// Stateful for the life of the process: one person is refused in the deployment's scope (REFUSED_EMAIL), so the
// erasure panel's lift works in dev once, then answers 409.

import { createHash } from 'node:crypto';
import { legalBasisError } from './mock-legal-basis.js';

/** The mock caller's sub (the dev mock's admin, as authStore's DEV_MOCK_SUB). */
const MOCK_CALLER_SUB = 'sub-admin-demo';

/** The path this module serves. */
export const LIFT_ROUTE = '/settings/erasure/agent-memory-lift';

/** A person the deployment's erasure refused (made-up address). */
const REFUSED_EMAIL = 'erased.person@example.com';

const EMAIL = /^[^@\s]{1,64}@[^@\s]{1,189}\.[^@\s]{1,63}$/;

/** Each refusal by scope (null: the deployment's) and address, with its tombstone's time and whether it is lifted. */
const refusals = new Map([[`deployment ${REFUSED_EMAIL}`, { at: '2026-01-04T09:03:00Z', lifted: false }]]);

/** Lift `body.email`'s refusal in `workspace` (null: the deployment's): `[status, body]`. */
export function liftRefusal(body, workspace) {
  const email = typeof body?.email === 'string' ? body.email.trim().toLowerCase() : '';
  if (!EMAIL.test(email)) return [400, { success: false, error: 'email is required: the erased address' }];
  const refused = legalBasisError(body?.reason, 'reason');
  if (refused) return [400, { success: false, error: refused }];
  const refusal = refusals.get(`${workspace ?? 'deployment'} ${email}`);
  if (!refusal) return [404, { success: false, error: "No refusal of this person to the agents' memory in this scope" }];
  if (refusal.lifted) {
    return [409, { success: false, error: "This person's refusal to the agents' memory is lifted already",
      code: 'already_lifted' }];
  }
  refusal.lifted = true;
  const hash = createHash('sha256').update(email).digest('hex');
  const key = workspace ? `${workspace}#${hash}` : hash;
  return [200, { success: true, lift: { tombstone_sk: key, tombstone_at: refusal.at, lifted_by: MOCK_CALLER_SUB,
    lifted_at: new Date().toISOString(), reason: body.reason.trim(), person_hash: hash } }];
}
