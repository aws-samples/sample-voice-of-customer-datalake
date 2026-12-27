/**
 * @fileoverview The SPA side of the `participants` pack writes — `create_participant_list` and `add_participants`
 * (docs/participants.md) — and the pure builder their card and executor share, so the card shows exactly who is
 * sent: `uniquePeople` collapses repeats of one address (compared case-insensitively, first row wins).
 *
 * The argument schemas and limits are the stream Lambda's own (`@stream/assistant/tools/client/participant-schemas`;
 * the registry parses each card with them); `participantSchemas.lockstep.test.ts` holds them to what the engagement
 * routes accept.
 *
 * @module assistant/approvals/participantSchemas
 */
import type { z } from 'zod'
import type { addParticipantsArgsSchema, createParticipantListArgsSchema } from '@stream/assistant/tools/client/participant-schemas'

export type AddParticipantsArgs = z.infer<typeof addParticipantsArgsSchema>
export type ParticipantPerson = AddParticipantsArgs['people'][number]
export type CreateParticipantListArgs = z.infer<typeof createParticipantListArgsSchema>

/** The rows sent, one per address (first occurrence wins), and how many repeats were dropped. */
export function uniquePeople(people: readonly ParticipantPerson[]): { people: ParticipantPerson[]; duplicates: number } {
  const seen = new Set<string>()
  const unique = people.filter((person) => {
    const key = person.email.toLowerCase()
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
  return { people: unique, duplicates: people.length - unique.length }
}
