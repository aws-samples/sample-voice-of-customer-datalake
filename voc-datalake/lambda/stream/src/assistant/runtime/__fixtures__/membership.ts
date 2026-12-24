/**
 * The workspace the run and session specs act in, and a membership double of it (session/workspace-member.ts
 * `WorkspaceMembership`): one source for the specs that ask who is a member and whether it is active.
 */
import type { WorkspaceMembership } from '../../session/workspace-member.js';

/** A well-formed workspace id: the one the doubles below answer for. */
export const FIXTURE_WS = 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8';

/** `members` are members of FIXTURE_WS, which is active; no other workspace has members or is active. */
export function membershipOf(...members: string[]): WorkspaceMembership {
  return {
    isMember: (ws, sub) => Promise.resolve(ws === FIXTURE_WS && members.includes(sub)),
    isActive: (ws) => Promise.resolve(ws === FIXTURE_WS),
  };
}
