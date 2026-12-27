/**
 * Tests for the CloudFront signing-key custom resource handler
 * (lambda/custom_resources/cdn_signing_keys.js), which core-cdn-signing.ts deploys.
 *
 * The behavior worth guarding is IDEMPOTENCE. CloudFormation invokes this on
 * every stack update, and rotating the keypair would invalidate every signed
 * URL already handed to a browser — including ones sitting in an open tab. So
 * "reuse what exists" is the contract, then (8.00.00, G151) "copy the old
 * secret's key once", and "generate" only for a deployment that has neither.
 * The same update copies the old design-tool tokens secret into its parameter
 * once; a parameter that exists is never overwritten.
 */
import { describe, it, expect, vi } from 'vitest';
// Plain CommonJS JavaScript, typed by a hand-written .d.ts sitting beside it:
// core-cdn-signing.ts ships that directory as a Lambda asset, which copies files
// verbatim, so nothing transpiles this handler.
import {
  handler,
  onEvent,
  generateKeyPair,
  generateDigestKey,
  readKeyMaterial,
  readTokens,
  PHYSICAL_RESOURCE_ID,
} from '../../lambda/custom_resources/cdn_signing_keys.js';

const PARAMETER = '/voc/cdn/signing-key';
const DESIGN_PARAMETER = '/voc/design/integrations';
const DIGEST_PARAMETER = '/voc/digest/key';
const KEY_ID = 'arn:aws:kms:us-east-1:111111111111:key/example';
const LEGACY_SECRET = 'voc-cdn-signing-key-111111111111-us-east-1';
const LEGACY_DESIGN_SECRET = 'voc/design-integrations-111111111111-us-east-1';

/** An SSM stand-in: `create` refuses a name that exists, as PutParameter with Overwrite false does. */
function fakeParameters(initial: Record<string, string> = {}) {
  const store = new Map(Object.entries(initial));
  return {
    store,
    get: vi.fn(async (name: string) => store.get(name)),
    create: vi.fn(async (name: string, value: string) => {
      if (store.has(name)) throw Object.assign(new Error('exists'), { name: 'ParameterAlreadyExists' });
      store.set(name, value);
    }),
    remove: vi.fn(async (name: string) => { store.delete(name); }),
  };
}

function fakeSecrets(values: Record<string, string> = {}) {
  return { get: vi.fn(async (secretId: string) => values[secretId]) };
}

function createEvent(requestType: string, extra: Record<string, string> = {}) {
  return {
    RequestType: requestType,
    ResourceProperties: {
      ParameterName: PARAMETER, KeyId: KEY_ID, LegacySecretName: LEGACY_SECRET,
      DesignParameterName: DESIGN_PARAMETER, LegacyDesignSecretName: LEGACY_DESIGN_SECRET, ...extra,
    },
  };
}

describe('generateKeyPair', () => {
  it('produces a PEM keypair CloudFront and both signers can read', () => {
    const { publicKeyPem, privateKeyPem } = generateKeyPair();

    // CloudFront requires the SPKI envelope; PKCS#8 is what Python's
    // `cryptography` and Node's `createSign` both accept.
    expect(publicKeyPem).toMatch(/^-----BEGIN PUBLIC KEY-----/);
    expect(privateKeyPem).toMatch(/^-----BEGIN PRIVATE KEY-----/);
  });

  it('produces a distinct key each call', () => {
    expect(generateKeyPair().privateKeyPem).not.toBe(generateKeyPair().privateKeyPem);
  });
});

describe('readKeyMaterial', () => {
  it('returns null for the random password CDK seeded the old secret with', () => {
    // The old Secret resource had to exist before the handler wrote to it, so CDK
    // seeded it. "Has a value" therefore does not mean "has a key".
    expect(readKeyMaterial('9RandomlyGeneratedPassword!')).toBeNull();
  });

  it.each([undefined, ''])('returns null for absent or empty input (%j)', (input) => {
    expect(readKeyMaterial(input)).toBeNull();
  });

  it('returns null for valid JSON that is not a key pair', () => {
    expect(readKeyMaterial(JSON.stringify({ password: 'x' }))).toBeNull();
    expect(readKeyMaterial(JSON.stringify(['not', 'an', 'object']))).toBeNull();
  });

  it('returns null when only the public half is present', () => {
    // A public-key-only value cannot sign; accepting it would produce URLs
    // that 403 with no obvious cause.
    const { publicKeyPem } = generateKeyPair();
    expect(readKeyMaterial(JSON.stringify({ publicKeyPem }))).toBeNull();
  });

  it('returns null when the public half is not a PEM public key', () => {
    const { privateKeyPem } = generateKeyPair();
    expect(readKeyMaterial(JSON.stringify({ publicKeyPem: 'nope', privateKeyPem }))).toBeNull();
  });

  it('round-trips a complete key pair', () => {
    const created = generateKeyPair();
    expect(readKeyMaterial(JSON.stringify(created))).toStrictEqual(created);
  });
});

describe('readTokens', () => {
  it('keeps an object holding a token, as it was stored', () => {
    const stored = JSON.stringify({ figma_token: 'f-1', github_token: '' });
    expect(readTokens(stored)).toBe(stored);
  });

  it.each([undefined, '', '{}', '{"figma_token":""}', '[]', 'not json'])('finds nothing to copy in %j', (stored) => {
    expect(readTokens(stored)).toBeNull();
  });
});

describe('handler arity (Node 24+ runtime contract)', () => {
  it('exposes at most two parameters, or the Node 24+ runtimes refuse to start', () => {
    // REGRESSION GUARD. The exported handler originally took `deps` as a third
    // parameter for test injection. The Node 24+ Lambda runtimes infer the
    // handler style from arity, read 3 as the removed `(event, context,
    // callback)` signature, and failed at init with "AWS Lambda has removed
    // support for callback-based function handlers" — before a single line of
    // this handler ran. Nothing short of a real deploy caught it, hence this.
    expect(handler.length).toBeLessThanOrEqual(2);
  });

  it('keeps the injectable seam on onEvent, off the entry point', () => {
    expect(typeof onEvent).toBe('function');
  });
});

describe('handler: the key pair', () => {
  it('generates and stores a keypair on a first create with no old secret, under the deployment key', async () => {
    const parameters = fakeParameters();

    const result = await onEvent(createEvent('Create'), { parameters, secrets: fakeSecrets() });

    expect(parameters.create).toHaveBeenCalledExactlyOnceWith(PARAMETER, expect.any(String), KEY_ID);
    const stored = JSON.parse(parameters.store.get(PARAMETER) ?? '{}');
    expect(stored.privateKeyPem).toMatch(/^-----BEGIN PRIVATE KEY-----/);
    // Only the PUBLIC half crosses back through CloudFormation.
    expect(result.Data?.PublicKeyPem).toBe(stored.publicKeyPem);
    expect(JSON.stringify(result)).not.toContain('PRIVATE KEY');
  });

  it('reuses the parameter\'s keypair on update instead of rotating it, and reads no old secret', async () => {
    const existing = generateKeyPair();
    const parameters = fakeParameters({ [PARAMETER]: JSON.stringify(existing), [DESIGN_PARAMETER]: '{}' });
    const secrets = fakeSecrets();

    const result = await onEvent(createEvent('Update'), { parameters, secrets });

    expect(parameters.create).not.toHaveBeenCalled();
    expect(secrets.get).not.toHaveBeenCalled();
    expect(result.Data?.PublicKeyPem).toBe(existing.publicKeyPem);
  });

  /** The upgrade step run twice over an old secret holding `old`. */
  async function upgradeTwice() {
    const old = generateKeyPair();
    const parameters = fakeParameters();
    const secrets = fakeSecrets({ [LEGACY_SECRET]: JSON.stringify(old) });
    const generate = vi.fn(generateKeyPair);
    const first = await onEvent(createEvent('Update'), { parameters, secrets, generateKeyPair: generate });
    const second = await onEvent(createEvent('Update'), { parameters, secrets, generateKeyPair: generate });
    return { old, parameters, generate, first, second };
  }

  it('copies the old secret\'s keypair (the upgrade step): no new one minted', async () => {
    const { old, parameters, generate } = await upgradeTwice();

    expect(generate).not.toHaveBeenCalled();
    expect(JSON.parse(parameters.store.get(PARAMETER) ?? '{}')).toStrictEqual(old);
  });

  it('answers the old secret\'s public key on every upgrade update', async () => {
    const { old, first, second } = await upgradeTwice();

    expect(first.Data?.PublicKeyPem).toBe(old.publicKeyPem);
    expect(second.Data?.PublicKeyPem).toBe(old.publicKeyPem);
  });

  it('copies the old secret\'s keypair once', async () => {
    const { parameters } = await upgradeTwice();

    expect(parameters.create.mock.calls.filter(([name]) => name === PARAMETER)).toHaveLength(1);
  });

  it('mints a key when the old secret holds only CDK\'s seed', async () => {
    const parameters = fakeParameters();

    const result = await onEvent(createEvent('Update'),
      { parameters, secrets: fakeSecrets({ [LEGACY_SECRET]: 'seeded-random-password' }) });

    expect(parameters.create).toHaveBeenCalledWith(PARAMETER, expect.any(String), KEY_ID);
    expect(result.Data?.PublicKeyPem).toMatch(/^-----BEGIN PUBLIC KEY-----/);
  });

  it('returns a stable public key across repeated updates', async () => {
    // A changing PublicKeyPem would replace the CloudFront PublicKey resource
    // on every deploy and break URLs already in flight.
    const parameters = fakeParameters();
    const secrets = fakeSecrets();
    const first = await onEvent(createEvent('Create'), { parameters, secrets });
    const second = await onEvent(createEvent('Update'), { parameters, secrets });
    const third = await onEvent(createEvent('Update'), { parameters, secrets });

    expect(second.Data?.PublicKeyPem).toBe(first.Data?.PublicKeyPem);
    expect(third.Data?.PublicKeyPem).toBe(first.Data?.PublicKeyPem);
  });

  it('never overwrites a parameter that holds no usable key: the deploy stops', async () => {
    const parameters = fakeParameters({ [PARAMETER]: 'hand-edited' });

    await expect(onEvent(createEvent('Update'), { parameters, secrets: fakeSecrets() }))
      .rejects.toThrow(/exists/);
    expect(parameters.store.get(PARAMETER)).toBe('hand-edited');
  });

  it('fails loudly when ParameterName or KeyId is missing', async () => {
    for (const properties of [{ KeyId: KEY_ID }, { ParameterName: PARAMETER }]) {
      await expect(onEvent({ RequestType: 'Create', ResourceProperties: properties },
        { parameters: fakeParameters(), secrets: fakeSecrets() })).rejects.toThrow(/ParameterName and KeyId/);
    }
  });

  it('propagates an unexpected parameter read failure instead of minting over the key', async () => {
    // Swallowing this would mean generating a SECOND keypair on top of a
    // perfectly good one, silently invalidating every URL in circulation.
    const parameters = {
      ...fakeParameters(),
      get: vi.fn(async () => { throw new Error('AccessDeniedException'); }),
    };

    await expect(onEvent(createEvent('Update'), { parameters, secrets: fakeSecrets() })).rejects.toThrow(/AccessDenied/);
    expect(parameters.create).not.toHaveBeenCalled();
  });

  it('propagates an old secret read failure instead of minting a new key', async () => {
    const parameters = fakeParameters();
    const secrets = { get: vi.fn(async () => { throw new Error('AccessDeniedException'); }) };

    await expect(onEvent(createEvent('Update'), { parameters, secrets })).rejects.toThrow(/AccessDenied/);
    expect(parameters.create).not.toHaveBeenCalled();
  });

  it('keeps one physical id for every request type', async () => {
    // Any change here makes CloudFormation issue a Delete for the old id.
    const parameters = fakeParameters({ [PARAMETER]: JSON.stringify(generateKeyPair()), [DESIGN_PARAMETER]: '{}' });

    for (const requestType of ['Create', 'Update', 'Delete']) {
      const result = await onEvent(createEvent(requestType), { parameters, secrets: fakeSecrets() });
      expect(result.PhysicalResourceId).toBe(PHYSICAL_RESOURCE_ID);
    }
  });
});

describe('handler: the design-tool tokens (the upgrade step)', () => {
  const tokens = JSON.stringify({ figma_token: 'f-1', github_token: 'g-1' });

  it('copies the old secret\'s tokens once, under the deployment key', async () => {
    const parameters = fakeParameters({ [PARAMETER]: JSON.stringify(generateKeyPair()) });
    const secrets = fakeSecrets({ [LEGACY_DESIGN_SECRET]: tokens });

    await onEvent(createEvent('Update'), { parameters, secrets });
    await onEvent(createEvent('Update'), { parameters, secrets });

    expect(parameters.store.get(DESIGN_PARAMETER)).toBe(tokens);
    expect(parameters.create).toHaveBeenCalledExactlyOnceWith(DESIGN_PARAMETER, tokens, KEY_ID);
  });

  it('never replaces tokens already saved in the parameter', async () => {
    const parameters = fakeParameters({ [PARAMETER]: JSON.stringify(generateKeyPair()), [DESIGN_PARAMETER]: '{"figma_token":"new"}' });

    await onEvent(createEvent('Update'), { parameters, secrets: fakeSecrets({ [LEGACY_DESIGN_SECRET]: tokens }) });

    expect(parameters.store.get(DESIGN_PARAMETER)).toBe('{"figma_token":"new"}');
    expect(parameters.create).not.toHaveBeenCalled();
  });

  it('writes nothing when the old secret holds no token (the settings API makes the parameter on its first save)', async () => {
    const parameters = fakeParameters({ [PARAMETER]: JSON.stringify(generateKeyPair()) });

    await onEvent(createEvent('Update'), { parameters, secrets: fakeSecrets({ [LEGACY_DESIGN_SECRET]: '{}' }) });

    expect(parameters.store.has(DESIGN_PARAMETER)).toBe(false);
  });
});

describe('handler: delete', () => {
  it('keeps both parameters by default (protectData)', async () => {
    const parameters = fakeParameters({ [PARAMETER]: 'k', [DESIGN_PARAMETER]: 't' });

    await onEvent(createEvent('Delete'), { parameters, secrets: fakeSecrets() });

    expect(parameters.remove).not.toHaveBeenCalled();
    expect(parameters.get).not.toHaveBeenCalled();
  });

  it('removes both parameters with -c protectData=false (RemoveOnDelete), reading no secret', async () => {
    const parameters = fakeParameters({ [PARAMETER]: 'k', [DESIGN_PARAMETER]: 't' });
    const secrets = fakeSecrets();

    await onEvent(createEvent('Delete', { RemoveOnDelete: 'true' }), { parameters, secrets });

    expect(parameters.remove.mock.calls).toStrictEqual([[PARAMETER], [DESIGN_PARAMETER]]);
    expect(parameters.store.size).toBe(0);
    expect(secrets.get).not.toHaveBeenCalled();
  });
});

describe('handler: the digest key (8.00.00, G79)', () => {
  const withDigest = { DigestParameterName: DIGEST_PARAMETER };

  it('mints 32 random bytes as hex, distinct each call', () => {
    expect(generateDigestKey()).toMatch(/^[0-9a-f]{64}$/);
    expect(generateDigestKey()).not.toBe(generateDigestKey());
  });

  it('mints the key once, under the deployment key, and never replaces it', async () => {
    const parameters = fakeParameters({ [PARAMETER]: JSON.stringify(generateKeyPair()) });
    const generateDigest = vi.fn(() => 'ab'.repeat(32));

    await onEvent(createEvent('Create', withDigest), { parameters, secrets: fakeSecrets(), generateDigestKey: generateDigest });
    await onEvent(createEvent('Update', withDigest), { parameters, secrets: fakeSecrets(), generateDigestKey: generateDigest });

    expect(parameters.store.get(DIGEST_PARAMETER)).toBe('ab'.repeat(32));
    expect(parameters.create).toHaveBeenCalledExactlyOnceWith(DIGEST_PARAMETER, 'ab'.repeat(32), KEY_ID);
    expect(generateDigest).toHaveBeenCalledExactlyOnceWith();
  });

  it('keeps a key already there', async () => {
    const parameters = fakeParameters({ [PARAMETER]: JSON.stringify(generateKeyPair()), [DIGEST_PARAMETER]: 'cd'.repeat(32) });

    await onEvent(createEvent('Update', withDigest), { parameters, secrets: fakeSecrets() });

    expect(parameters.store.get(DIGEST_PARAMETER)).toBe('cd'.repeat(32));
    expect(parameters.create).not.toHaveBeenCalled();
  });

  it('removes it with the others only with -c protectData=false', async () => {
    const parameters = fakeParameters({ [PARAMETER]: 'k', [DESIGN_PARAMETER]: 't', [DIGEST_PARAMETER]: 'd' });

    await onEvent(createEvent('Delete', withDigest), { parameters, secrets: fakeSecrets() });
    expect(parameters.remove).not.toHaveBeenCalled();

    await onEvent(createEvent('Delete', { ...withDigest, RemoveOnDelete: 'true' }), { parameters, secrets: fakeSecrets() });
    expect(parameters.remove.mock.calls).toStrictEqual([[PARAMETER], [DESIGN_PARAMETER], [DIGEST_PARAMETER]]);
  });
});
