import { describe, expect, it } from 'vitest';
import { documentLabel } from './document-label.js';

describe('documentLabel (the persona round and the SPA mention menu)', () => {
  it.each([
    [{ title: 'Plan', version: 3 }, 'Plan (v3)'],
    [{ title: 'Plan (v3)', version: 3 }, 'Plan (v3)'],
    [{ title: '  Plan  ', version: 2 }, 'Plan (v2)'],
    [{ title: '  ', version: undefined }, 'Untitled'],
    [{ title: undefined, version: 1 }, 'Untitled (v1)'],
    [{ title: 'Notes', version: undefined }, 'Notes'],
    [{ title: 'Notes' }, 'Notes'],
  ])('%o → %s', (document, expected) => {
    expect(documentLabel(document)).toBe(expected);
  });
});
