/**
 * The person's own walk (lambda/jobs/retention/person_own_data.py `_projection`) reads exactly what its Query grant
 * names (retention-person-data.ts): the keys and the fields shared/review_copies.py says name a row's cited reviews.
 * A field the code adds without the grant would make every erasure by email fail with AccessDenied; one the grant
 * keeps without the code is a read nobody needs (the PR #606 review).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';

import { PERSON_CONVERSATION_READ, PERSON_MEMORY_READ } from './retention-person-data';

const REVIEW_COPIES = readFileSync(join(__dirname, '..', '..', 'lambda', 'shared', 'review_copies.py'), 'utf8');
const HUMAN_DOCUMENTS = readFileSync(join(__dirname, '..', '..', 'lambda', 'shared', 'human_documents.py'), 'utf8');

/** The string items of the Python tuple `name: Final = (...)` in `source`. */
function tupleOf(source: string, name: string): string[] {
  const body = new RegExp(`^${name}: Final = \\(([^)]*)\\)`, 'm').exec(source)?.[1] ?? '';
  return [...body.matchAll(/'([^']+)'/g)].map((match) => match[1] ?? '');
}

describe('the person\'s own walk\'s Query grants', () => {
  it('name a conversation\'s keys and its citing fields, as the walk projects them', () => {
    const fields = tupleOf(REVIEW_COPIES, 'CONVERSATION_FIELDS');
    expect(fields).not.toHaveLength(0);
    expect(PERSON_CONVERSATION_READ).toStrictEqual(['pk', 'sk', ...fields]);
  });

  it('name a memory\'s keys and its cited ids alone', () => {
    expect(REVIEW_COPIES).toMatch(/^MEMORY_CITED: Final = CITED_FIELD$/m);
    const cited = /^CITED_FIELD: Final = '([^']+)'$/m.exec(HUMAN_DOCUMENTS)?.[1];
    expect(PERSON_MEMORY_READ).toStrictEqual(['pk', 'sk', cited]);
  });
});
