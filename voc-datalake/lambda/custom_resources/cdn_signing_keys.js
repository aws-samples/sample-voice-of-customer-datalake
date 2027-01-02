'use strict';
/**
 * Custom resource: mint the RSA keypair that signs CloudFront URLs for the
 * private `/avatars/*` and `/prototypes/*` cache behaviors (issue #229), kept
 * in an SSM Parameter Store SecureString (8.00.00, G151: standard tier, no
 * monthly fee; lib/utils/deployment-parameters.ts), and the upgrade step that
 * moves the deployment's two Secrets Manager secrets into such parameters once.
 *
 * WHY A CUSTOM RESOURCE AT ALL
 * CloudFront needs the PUBLIC key at CloudFormation time, and the PRIVATE key
 * must never appear in the template, in `cdk diff`, or in stack events. Two
 * non-options ruled that out:
 *   - generating the keypair at SYNTH time would make every synth produce a
 *     different template, which `core-stack.test.ts` asserts against on
 *     purpose ("synthesizes deterministically — no per-synth password churn").
 *   - a KMS asymmetric key cannot sign for CloudFront: `kms:Sign` offers only
 *     the SHA-256/384/512 RSA variants, and CloudFront requires RSA-SHA1.
 * And CloudFormation cannot create a SecureString at all.
 *
 * SO: this handler generates the keypair at DEPLOY time, writes it straight to
 * the parameter (never through CloudFormation), and returns only the public
 * half. CDK feeds that into `cloudfront.PublicKey` + `cloudfront.KeyGroup`, so
 * CloudFormation still owns those two resources and their ordering.
 *
 * THE UPGRADE STEP (once, on the update that brings 8.00.00). Before, the key
 * pair lived in the secret `voc-cdn-signing-key-<account>-<region>` and the
 * design-tool tokens in `voc/design-integrations-<account>-<region>`. For each,
 * when its parameter does not exist yet and the old secret (`LegacySecretName`,
 * `LegacyDesignSecretName`) holds a value, that value is copied into the
 * parameter: the same key pair (so the CloudFront public key does not change and
 * no URL already handed out breaks) and the same tokens. A parameter that exists
 * is never overwritten, so the copy happens once. CloudFormation removes the old
 * secrets from the stack only after this update succeeded (its cleanup phase).
 *
 * Node, not Python: `crypto.generateKeyPairSync` is stdlib, so this needs no
 * layer and no bundling. Plain CommonJS because core-cdn-signing.ts ships this
 * directory as an asset, which copies files verbatim.
 *
 * IDEMPOTENT BY CONSTRUCTION. Rotating the key would invalidate every URL
 * already handed to a browser, and CloudFormation calls this on every stack
 * update. So an existing keypair is REUSED and the same public key returned;
 * only an absent parameter triggers a copy or a generation. A parameter that
 * exists but holds no usable key pair (a hand edit) is never overwritten: the
 * create refuses it (ParameterAlreadyExists) and the deploy stops, naming it.
 *
 * THE DIGEST KEY (8.00.00, G79). The same resource mints, once, the
 * deployment's digest key (`DigestParameterName`, `/[<prefix>-]voc/digest/key`):
 * 32 random bytes, hex, that keys the HMAC a short-lived row names a person's
 * address by (lambda/shared/deployment_digest.py). An existing value is never
 * replaced (a new key only starts the counters again, but nothing gains from it).
 *
 * DELETE. With `RemoveOnDelete` = 'true' (`-c protectData=false`: deleting the
 * stack is a full cleanup) the stack's delete removes every parameter; otherwise
 * they stay, like every other store of the deployment's data (docs/deployment.md).
 */
const crypto = require('crypto');

/**
 * Stable across every update: a changing physical id makes CloudFormation
 * DELETE the previous resource, which here would orphan the CloudFront public
 * key while the distribution still referenced it.
 */
const PHYSICAL_RESOURCE_ID = 'voc-cdn-signing-keys';

/** CloudFront requires 2048-bit RSA for signing keys. */
const MODULUS_LENGTH = 2048;

/** The digest key's length in bytes (lambda/shared/deployment_digest.py `KEY_BYTES`). */
const DIGEST_KEY_BYTES = 32;

/** A fresh digest key: 32 random bytes, hex. */
function generateDigestKey() {
  return crypto.randomBytes(DIGEST_KEY_BYTES).toString('hex');
}

function generateKeyPair() {
  const { publicKey, privateKey } = crypto.generateKeyPairSync('rsa', {
    modulusLength: MODULUS_LENGTH,
    // spki/pem gives the `-----BEGIN PUBLIC KEY-----` envelope CloudFront
    // wants; pkcs8 is read by both Python's `cryptography` and Node's
    // `crypto.createSign`, the two signers that consume this.
    publicKeyEncoding: { type: 'spki', format: 'pem' },
    privateKeyEncoding: { type: 'pkcs8', format: 'pem' },
  });
  return { publicKeyPem: publicKey, privateKeyPem: privateKey };
}

/**
 * Pull a previously minted keypair out of a stored string (the parameter's, or
 * the old secret's). Returns null when there is nothing usable: the old secret
 * was seeded by CDK with a random password before the first run filled it.
 * Both halves must be there — a value holding only the public key cannot sign,
 * and silently returning it would produce URLs that 403.
 */
function readKeyMaterial(stored) {
  const parsed = parseObject(stored);
  if (parsed === null) return null;
  const { publicKeyPem, privateKeyPem } = parsed;
  if (typeof publicKeyPem !== 'string' || !publicKeyPem.startsWith('-----BEGIN PUBLIC KEY-----')) return null;
  if (typeof privateKeyPem !== 'string' || !privateKeyPem.includes('PRIVATE KEY')) return null;
  return { publicKeyPem, privateKeyPem };
}

/** A stored string's JSON object, or null for none, for text that is not JSON and for JSON that is not an object. */
function parseObject(stored) {
  if (!stored) return null;
  let parsed;
  try {
    parsed = JSON.parse(stored);
  } catch {
    return null;
  }
  return typeof parsed === 'object' && parsed !== null && !Array.isArray(parsed) ? parsed : null;
}

/**
 * The old design secret's tokens worth copying: its JSON object when it holds
 * at least one non-empty string (the settings API wrote nothing else), else null.
 */
function readTokens(stored) {
  const parsed = parseObject(stored);
  if (parsed === null) return null;
  const set = Object.values(parsed).some((value) => typeof value === 'string' && value !== '');
  return set ? JSON.stringify(parsed) : null;
}

function defaultParametersClient() {
  // Required lazily so importing this module in a unit test never needs the
  // AWS SDK, and so the SDK bundled with the Node runtime is used at runtime.
  const { SSMClient, GetParameterCommand, PutParameterCommand, DeleteParameterCommand } = require('@aws-sdk/client-ssm');
  const client = new SSMClient({});
  return {
    async get(name) {
      try {
        const out = await client.send(new GetParameterCommand({ Name: name, WithDecryption: true }));
        return out.Parameter?.Value;
      } catch (error) {
        // Not there yet is an expected state (the first deploy, the upgrade).
        // Anything else is real and must not be swallowed, or we would mint a
        // SECOND keypair over a perfectly good one.
        if (error?.name === 'ParameterNotFound') return undefined;
        throw error;
      }
    },
    async create(name, value, keyId) {
      // Overwrite false: a parameter that appeared meanwhile is never replaced (ParameterAlreadyExists raises).
      await client.send(new PutParameterCommand({
        Name: name, Value: value, Type: 'SecureString', KeyId: keyId, Tier: 'Standard', Overwrite: false,
      }));
    },
    async remove(name) {
      try {
        await client.send(new DeleteParameterCommand({ Name: name }));
      } catch (error) {
        if (error?.name !== 'ParameterNotFound') throw error;
      }
    },
  };
}

function defaultSecretsClient() {
  const { SecretsManagerClient, GetSecretValueCommand } = require('@aws-sdk/client-secrets-manager');
  const client = new SecretsManagerClient({});
  return {
    async get(secretId) {
      try {
        const out = await client.send(new GetSecretValueCommand({ SecretId: secretId }));
        return out.SecretString;
      } catch (error) {
        // An old secret that is not there (a deployment born on 8.00.00, or one already moved and cleaned up) has
        // nothing to copy. Any other failure stops the deploy rather than mint over a key it could not read.
        if (error?.name === 'ResourceNotFoundException') return undefined;
        throw error;
      }
    },
  };
}

/** The key pair the parameter holds: reused, else copied once from the old secret, else minted. */
async function ensureKeyPair(props, parameters, secrets, generate) {
  const existing = readKeyMaterial(await parameters.get(props.ParameterName));
  if (existing) return existing;
  const legacy = props.LegacySecretName ? readKeyMaterial(await secrets.get(props.LegacySecretName)) : null;
  const pair = legacy ?? generate();
  // Store BOTH halves. The public half is not a secret, but keeping it beside
  // the private one is what makes the reuse check above possible without
  // calling CloudFront to read the key back.
  await parameters.create(props.ParameterName, JSON.stringify(pair), props.KeyId);
  return pair;
}

/** The old design secret's tokens copied once into their parameter, when it does not exist yet. */
async function copyDesignTokens(props, parameters, secrets) {
  if (!props.DesignParameterName || !props.LegacyDesignSecretName) return;
  if ((await parameters.get(props.DesignParameterName)) !== undefined) return;
  const tokens = readTokens(await secrets.get(props.LegacyDesignSecretName));
  if (tokens !== null) await parameters.create(props.DesignParameterName, tokens, props.KeyId);
}

/** The deployment's digest key minted once into its parameter, when it does not exist yet (never replaced). */
async function ensureDigestKey(props, parameters, generate) {
  if (!props.DigestParameterName) return;
  if ((await parameters.get(props.DigestParameterName)) !== undefined) return;
  await parameters.create(props.DigestParameterName, generate(), props.KeyId);
}

/**
 * The actual logic, with its collaborators injected so tests need no AWS SDK.
 *
 * Kept SEPARATE from `exports.handler` because of a sharp edge in the Node 24+
 * Lambda runtimes (it runs nodejs26.x): they infer the handler style from the function's ARITY, so a
 * three-parameter handler is taken for the legacy `(event, context, callback)`
 * signature — support for which the Node 24 runtime removed.
 *
 * @param {object} event CloudFormation custom resource event.
 * @param {object} [deps] Injection seam for tests.
 */
async function onEvent(event, deps) {
  const requestType = event.RequestType;
  const props = event.ResourceProperties ?? {};
  const parameters = deps?.parameters ?? defaultParametersClient();

  if (requestType === 'Delete') {
    // Kept unless the deployment deletes its data with the stack (-c protectData=false).
    if (props.RemoveOnDelete === 'true') {
      for (const name of [props.ParameterName, props.DesignParameterName, props.DigestParameterName]) {
        if (name) await parameters.remove(name);
      }
    }
    return { PhysicalResourceId: PHYSICAL_RESOURCE_ID };
  }

  if (!props.ParameterName || !props.KeyId) {
    throw new Error('ParameterName and KeyId resource properties are required');
  }

  const secrets = deps?.secrets ?? defaultSecretsClient();
  const pair = await ensureKeyPair(props, parameters, secrets, deps?.generateKeyPair ?? generateKeyPair);
  await copyDesignTokens(props, parameters, secrets);
  await ensureDigestKey(props, parameters, deps?.generateDigestKey ?? generateDigestKey);

  return {
    PhysicalResourceId: PHYSICAL_RESOURCE_ID,
    Data: { PublicKeyPem: pair.publicKeyPem },
  };
}

/**
 * CloudFormation entry point. ONE parameter on purpose — see onEvent above for
 * why arity matters on the Node 24+ runtimes.
 */
exports.handler = async (event) => onEvent(event);

exports.onEvent = onEvent;
exports.generateKeyPair = generateKeyPair;
exports.generateDigestKey = generateDigestKey;
exports.readKeyMaterial = readKeyMaterial;
exports.readTokens = readTokens;
exports.PHYSICAL_RESOURCE_ID = PHYSICAL_RESOURCE_ID;
