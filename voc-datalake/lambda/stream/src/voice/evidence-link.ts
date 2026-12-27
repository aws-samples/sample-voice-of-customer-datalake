/**
 * The relay's one way to its session's evidence (8.00.00, G27): a presigned GET the projects API wrote into the
 * session row at the mint (lambda/shared/voice_sessions.py `evidence_link`), which the activating update answers
 * (store.ts `activate`). The relay's role holds no `s3:GetObject` (lib/stacks/voice-relay.ts), so IAM, not only this
 * code, holds a relay to the one evidence object the API signed for its session; the link lives the activate window
 * only (`EVIDENCE_LINK_SECONDS`: the row's `connect_by` and the clocks' skew once more for this fetch).
 *
 * Before any request the link is checked: it must be there (a row minted before 8.00.00 has none), name the raw
 * bucket over HTTPS and this session's own `evidence.json` under the prefix the same update answered, and not be past
 * its signed `X-Amz-Date` + `X-Amz-Expires` by the relay's clock. Each refusal is an `EvidenceLinkError` whose name
 * says which (`EvidenceLinkMissing`, `EvidenceLinkForeign`, `EvidenceLinkExpired`): the session ends `refused` and the
 * log line names the cause. The link is a credential for one object: it is never logged, never sent to the browser,
 * and a failed fetch reports its HTTP status only.
 */

type EvidenceLinkFault = 'missing' | 'foreign' | 'expired';

const FAULT_NAMES: Readonly<Record<EvidenceLinkFault, string>> = {
  missing: 'EvidenceLinkMissing',
  foreign: 'EvidenceLinkForeign',
  expired: 'EvidenceLinkExpired',
};

const FAULT_TEXT: Readonly<Record<EvidenceLinkFault, string>> = {
  missing: 'The voice session has no evidence link: start a new session',
  foreign: 'The voice session\'s evidence link is not its own: start a new session',
  expired: 'The voice session\'s evidence link has expired: start a new session',
};

/** A session's evidence link the relay will not fetch; its name says why (a log line carries the name only). */
export class EvidenceLinkError extends Error {
  constructor(fault: EvidenceLinkFault) {
    super(FAULT_TEXT[fault]);
    this.name = FAULT_NAMES[fault];
  }
}

/** Where a session's evidence is: the raw bucket in the relay's Region, and the prefix its row names. */
export interface EvidencePlace {
  bucket: string;
  region: string;
  prefix: string;
}

/** SigV4's `X-Amz-Date`, `YYYYMMDDTHHMMSSZ`. */
const AMZ_DATE = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z$/;

/** The hosts S3 presigns the raw bucket's objects on: its Regional virtual-hosted name, and the legacy global one
 *  botocore still uses in us-east-1. */
function bucketHosts({ bucket, region }: EvidencePlace): string[] {
  return [`${bucket}.s3.${region}.amazonaws.com`, `${bucket}.s3.amazonaws.com`];
}

function parsed(link: string): URL {
  try {
    return new URL(link);
  } catch {
    throw new EvidenceLinkError('foreign');
  }
}

/** The epoch milliseconds after which the link's signature is dead; NaN when it does not say. */
function deadOf(url: URL): number {
  const signed = url.searchParams.get('X-Amz-Date') ?? '';
  const expires = Number(url.searchParams.get('X-Amz-Expires') ?? '');
  if (!AMZ_DATE.test(signed) || !Number.isInteger(expires) || expires <= 0) return Number.NaN;
  return Date.parse(signed.replace(AMZ_DATE, '$1-$2-$3T$4:$5:$6Z')) + expires * 1000;
}

/**
 * The link to fetch, checked against the session's place and the relay's clock: an `EvidenceLinkError` when it is
 * missing, names anything but this session's `evidence.json` in the raw bucket over HTTPS, or is past its expiry.
 */
export function checkedEvidenceLink(link: unknown, place: EvidencePlace, now: Date): string {
  if (typeof link !== 'string' || link === '') throw new EvidenceLinkError('missing');
  const url = parsed(link);
  if (url.protocol !== 'https:' || url.port !== '' || url.username !== '' || url.password !== ''
    || !bucketHosts(place).includes(url.hostname) || url.pathname !== `/${place.prefix}evidence.json`) {
    throw new EvidenceLinkError('foreign');
  }
  const dead = deadOf(url);
  if (Number.isNaN(dead)) throw new EvidenceLinkError('foreign');
  if (now.getTime() > dead) throw new EvidenceLinkError('expired');
  // The link as signed: a re-serialised URL could change an encoding the signature covers.
  return link;
}
