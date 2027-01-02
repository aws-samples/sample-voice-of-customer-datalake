import { describe, expect, it } from 'vitest';

import { checkedEvidenceLink, EvidenceLinkError } from './evidence-link.js';
import { SESSION_ID } from './voice-fixtures.js';

const PREFIX = `scratch/voice/${SESSION_ID}/`;
const PLACE = { bucket: 'voc-raw', region: 'us-east-1', prefix: PREFIX };
/** The link's signing time and its last valid instant (80 s: the activate window and one more skew). */
const SIGNED = '20261121T120000Z';
const LAST = new Date('2026-11-21T12:01:20.000Z');

function link(path = `/${PREFIX}evidence.json`, { host = 'voc-raw.s3.us-east-1.amazonaws.com', scheme = 'https',
  signed = SIGNED, expires = '80' } = {}): string {
  return `${scheme}://${host}${path}?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Date=${signed}&X-Amz-Expires=${expires}`
    + '&X-Amz-SignedHeaders=host&X-Amz-Signature=abc';
}

function faultOf(value: unknown, now = LAST): string | undefined {
  try {
    checkedEvidenceLink(value, PLACE, now);
    return undefined;
  } catch (error) {
    return error instanceof EvidenceLinkError ? error.name : 'other';
  }
}

describe('the relay\'s evidence link (G27)', () => {
  it('takes its own session\'s evidence in the raw bucket, Regional or global host, until its last signed second, as signed', () => {
    const global = link(undefined, { host: 'voc-raw.s3.amazonaws.com' });
    expect([checkedEvidenceLink(link(), PLACE, LAST), checkedEvidenceLink(global, PLACE, LAST)]).toStrictEqual([link(), global]);
  });

  it('says a missing link is missing (a row minted before 8.00.00)', () => {
    expect([faultOf(''), faultOf(undefined), faultOf(42)]).toStrictEqual(
      ['EvidenceLinkMissing', 'EvidenceLinkMissing', 'EvidenceLinkMissing']);
  });

  it('says a link past its signed expiry by the relay\'s clock is expired', () => {
    expect(faultOf(link(), new Date(LAST.getTime() + 1000))).toBe('EvidenceLinkExpired');
  });

  it.each([
    ['another session\'s object', link('/scratch/voice/vs_another/evidence.json')],
    ['another object of the session', link(`/${PREFIX}transcript/part-0001.json`)],
    ['another bucket', link(undefined, { host: 'elsewhere.s3.us-east-1.amazonaws.com' })],
    ['a host that only starts with the bucket', link(undefined, { host: 'voc-raw.s3.us-east-1.amazonaws.com.example.org' })],
    ['plain HTTP', link(undefined, { scheme: 'http' })],
    ['no signing time', link(undefined, { signed: 'yesterday' })],
    ['no expiry', link(undefined, { expires: '' })],
    ['not a URL', 'evidence.json'],
  ])('refuses %s as foreign', (_case, value) => {
    expect(faultOf(value)).toBe('EvidenceLinkForeign');
  });

  it('never puts the link in its error: the message is the fault alone', () => {
    expect(() => checkedEvidenceLink(link(), PLACE, new Date(LAST.getTime() + 1000)))
      .toThrow(/^The voice session's evidence link has expired: start a new session$/);
  });
});
