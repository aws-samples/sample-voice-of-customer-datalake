import { describe, expect, it } from 'vitest';

import { trimEnds } from './trim-ends';

const DASHES = new Set(['_', '-']);

describe('trimEnds', () => {
  it('trims one set from both ends and keeps it inside', () => {
    expect(trimEnds('-_a-b_-', DASHES)).toBe('a-b');
  });

  it('trims each end by its own set', () => {
    expect(trimEnds('("a@example.com").', new Set(['(', '"']), new Set([')', '"', '.']))).toBe('a@example.com');
    expect(trimEnds('.a(', new Set(['(']), new Set(['.']))).toBe('.a(');
  });

  it('leaves nothing of a text made only of trimmed characters', () => {
    expect(trimEnds('-_-', DASHES)).toBe('');
    expect(trimEnds('', DASHES)).toBe('');
  });
});
