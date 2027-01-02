/* eslint-disable @typescript-eslint/explicit-function-return-type */
import { copyFileSync, existsSync, readdirSync } from 'node:fs';
import { mkdir, readFile, writeFile, rm, rename } from 'node:fs/promises';
import { resolve, join } from 'node:path';
import { execSync } from 'node:child_process';
import { compactTemplate } from './compact-template.mjs';

// ─────────────────────────────────────────────────────────────────────────────
// File I/O Utilities
// ─────────────────────────────────────────────────────────────────────────────

const readJSON = async (path) => {
  try {
    return JSON.parse(await readFile(path, 'utf-8'));
  } catch (err) {
    console.error(err);
    console.error(`Unable to read JSON file ${path}`);
    return null;
  }
};

// CloudFormation refuses a template read from S3 above 1 MB (Workshop Studio deploys each one from its assets bucket):
// https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cloudformation-limits.html
const TEMPLATE_MAX_BYTES = 1_000_000;
// A template past this share of the limit still converts, with a warning: the next resources will not fit.
const TEMPLATE_WARN_SHARE = 0.9;

/**
 * A Workshop template written compact (no indentation: whitespace only costs bytes, CloudFormation and Workshop
 * Studio parse the JSON). False, with nothing written, when it is past CloudFormation's template limit.
 */
const writeTemplate = async (content, path, stackName) => {
  const body = JSON.stringify(content);
  const bytes = Buffer.byteLength(body, 'utf8');
  const share = `${bytes.toLocaleString('en-US')} of ${TEMPLATE_MAX_BYTES.toLocaleString('en-US')} bytes`;
  if (bytes > TEMPLATE_MAX_BYTES) {
    console.error(`✗ ${stackName}: ${share}, past CloudFormation's template limit; move resources out of the stack`);
    return false;
  }
  if (bytes >= TEMPLATE_MAX_BYTES * TEMPLATE_WARN_SHARE) {
    console.warn(`⚠ ${stackName}: ${share}, near CloudFormation's template limit`);
  }
  try {
    await writeFile(path, body);
  } catch (err) {
    console.error(err);
    console.error(`Unable to write template ${path}`);
    return false;
  }
  console.log(`✓ ${stackName} → ${path} (${share})`);
  return true;
};

const ensureDir = (dir) => mkdir(dir, { recursive: true });

const cleanDir = async (dir) => {
  if (existsSync(dir)) {
    for (const entry of readdirSync(dir)) {
      await rm(join(dir, entry), { recursive: true, force: true });
    }
  } else {
    await ensureDir(dir);
  }
};

// ─────────────────────────────────────────────────────────────────────────────
// Asset Processing
// ─────────────────────────────────────────────────────────────────────────────

const processFileAssets = async (assets, basePath, assetsOutDir) => {
  for (const file of Object.values(assets.files)) {
    const { packaging, path: srcPath } = file.source;
    if (packaging !== 'zip' && packaging !== 'file') continue;
    if (packaging === 'file' && !srcPath.endsWith('.tar') && !srcPath.endsWith('.zip')) continue;

    const destKey = getDestinationKey(file.destinations);
    if (!destKey) {
      console.error(`No destination key found for asset: ${JSON.stringify(file)}`);
      continue;
    }

    const fileName = file.destinations[destKey].objectKey;
    const assetPath = join(basePath, srcPath);

    try {
      await ensureDir(assetsOutDir);

      if (packaging === 'zip') {
        console.log(`Running: zip -r ${fileName} ./ (in ${assetPath})`);
        execSync(`zip -r ${fileName} ./`, { cwd: assetPath, stdio: 'inherit' });
        await rename(resolve(assetPath, fileName), resolve(assetsOutDir, fileName));
      } else {
        console.log(`Copying file asset: ${fileName}`);
        // A direct copy, not `cp` through a shell: the paths come from the synthesized
        // template, and a shell would reinterpret quotes or `$` in them.
        copyFileSync(join(basePath, srcPath), resolve(assetsOutDir, fileName));
        console.log(`✓ Copied file asset to ${resolve(assetsOutDir, fileName)}`);
      }
    } catch (err) {
      console.error(err);
      console.error(`Failed to process ${packaging} asset ${fileName}`);
    }
  }
};

// ─────────────────────────────────────────────────────────────────────────────
// Template Transformation Helpers
// ─────────────────────────────────────────────────────────────────────────────

const getDestinationKey = (destinations) => {
  const keys = Object.keys(destinations || {});
  return keys.find((k) => k.startsWith('current_account-')) || keys[0];
};

const createS3KeyRef = (originalKey) => ({
  'Fn::Sub': [`\${Prefix}${originalKey}`, { Prefix: { Ref: 'AssetPrefix' } }],
});

const cleanTemplateMetadata = (template) => {
  delete template.Rules;
  delete template.Parameters?.BootstrapVersion;
  delete template.Resources?.Metadata;
  delete template.Resources?.CDKMetadata;
  delete template.Conditions?.CDKMetadataAvailable;

  for (const resource of Object.values(template.Resources)) {
    delete resource.Metadata;
  }
};

const addAssetParameters = (template) => {
  template.Parameters.AssetBucket = {
    Type: 'String',
    Description: 'Name of the Amazon S3 Bucket where the assets related to this stack will be found.',
  };
  template.Parameters.AssetPrefix = {
    Type: 'String',
    Description: 'Prefix of the Amazon S3 Bucket where the assets related to this stack are.',
  };
};

const updateLambdaS3References = (template) => {
  for (const resource of Object.values(template.Resources)) {
    const { Type, Properties } = resource;

    if (Type === 'AWS::Lambda::LayerVersion') {
      Properties.Content.S3Bucket = { Ref: 'AssetBucket' };
      Properties.Content.S3Key = createS3KeyRef(Properties.Content.S3Key);
    } else if (Type === 'AWS::Lambda::Function' && !Properties.Code?.ZipFile && !Properties.Code?.ImageUri) {
      Properties.Code.S3Bucket = { Ref: 'AssetBucket' };
      Properties.Code.S3Key = createS3KeyRef(Properties.Code.S3Key);
    }
  }
};

const updateIAMPolicies = (template) => {
  for (const resource of Object.values(template.Resources)) {
    if (resource.Type !== 'AWS::IAM::Policy') continue;

    const statements = resource.Properties?.PolicyDocument?.Statement;
    if (!Array.isArray(statements)) continue;

    for (const statement of statements) {
      const actions = statement.Action || [];
      const hasS3Get = actions.includes('s3:GetObject') || actions.includes('s3:GetObjectVersion');

      if (hasS3Get && typeof statement.Resource === 'string' &&
          statement.Resource.includes('arn:aws:s3:::') && statement.Resource.includes('.tar')) {
        statement.Resource = {
          'Fn::Sub': ['arn:aws:s3:::${Bucket}/${Prefix}*', {
            Bucket: { Ref: 'AssetBucket' },
            Prefix: { Ref: 'AssetPrefix' },
          }],
        };
      }
    }
  }
};

const updateBucketDeployment = (template) => {
  for (const resource of Object.values(template.Resources)) {
    if (resource.Type !== 'Custom::CDKBucketDeployment') continue;

    const props = resource.Properties;
    props.SourceBucketNames?.forEach((_, i) => {
      props.SourceBucketNames[i] = { Ref: 'AssetBucket' };
    });
    props.SourceObjectKeys?.forEach((key, i) => {
      props.SourceObjectKeys[i] = createS3KeyRef(key);
    });

    // Update associated IAM policy
    const policyKey = Object.keys(template.Resources).findLast(
      (k) => k.startsWith('CustomCDKBucketDeployment') && template.Resources[k].Type === 'AWS::IAM::Policy'
    );
    if (policyKey) {
      template.Resources[policyKey].Properties.PolicyDocument.Statement[0].Resource = [
        { 'Fn::Sub': ['arn:aws:s3:::${AssetBucket}', { AssetBucket: { Ref: 'AssetBucket' } }] },
        { 'Fn::Sub': ['arn:aws:s3:::${AssetBucket}/${AssetPrefix}*', {
          AssetBucket: { Ref: 'AssetBucket' },
          AssetPrefix: { Ref: 'AssetPrefix' },
        }]},
      ];
    }
  }
};

// ─────────────────────────────────────────────────────────────────────────────
// Hardcoded Value Replacement
// ─────────────────────────────────────────────────────────────────────────────

// An account id is twelve digits standing alone (an ARN's `:123456789012:`, a whole string), never twelve digits
// inside a longer token: a CDK export name's hash (`…WorkspacesTable4AC3508647701744`) holds digit runs that are not
// an account, and rewriting them broke the import of that export.
const ACCOUNT_ID = /(?<![A-Za-z0-9])\d{12}(?![A-Za-z0-9])/g;

const detectRegionAndAccount = (templateStr) => {
  const accountMatches = templateStr.match(ACCOUNT_ID) || [];
  const accountCounts = accountMatches.reduce((acc, id) => ({ ...acc, [id]: (acc[id] || 0) + 1 }), {});
  const account = Object.entries(accountCounts).sort((a, b) => b[1] - a[1])[0]?.[0];

  const regionMatch = templateStr.match(/(eu-west-\d|us-east-\d|us-west-\d|ap-southeast-\d|ap-northeast-\d|eu-central-\d|ap-south-\d|sa-east-\d|ca-central-\d)/);

  return { region: regionMatch?.[1], account };
};

const replaceHardcodedValues = (obj, region, accountId, parentKey = '', isInFnJoin = false) => {
  if (typeof obj === 'string') {
    if (/[a-f0-9]{64}\.zip/.test(obj)) return obj; // Skip asset hashes

    if (parentKey === 'AvailabilityZone' && obj.match(new RegExp(`${region}[a-z]`))) {
      const azIndex = obj.replace(region, '').charCodeAt(0) - 97;
      return { 'Fn::Select': [azIndex, { 'Fn::GetAZs': { Ref: 'AWS::Region' } }] };
    }

    let result = obj;
    if (accountId) {
      result = result.replace(new RegExp(`(?<![A-Za-z0-9])${accountId}(?![A-Za-z0-9])`, 'g'), '${AWS::AccountId}');
    }
    if (region && result.includes(region) && !result.match(new RegExp(`${region}[a-z]`))) {
      result = result.replace(new RegExp(region, 'g'), '${AWS::Region}');
    }

    if (result === obj) return obj;
    if (result === '${AWS::AccountId}') return { Ref: 'AWS::AccountId' };
    if (result === '${AWS::Region}') return { Ref: 'AWS::Region' };
    if (result.includes('${AWS::') && parentKey !== 'Fn::Sub') return { 'Fn::Sub': result };
    return result;
  }

  if (Array.isArray(obj)) {
    const isFnJoinArray = parentKey === 'Fn::Join';
    return obj.map((item, idx) => replaceHardcodedValues(item, region, accountId, parentKey, isFnJoinArray && idx === 1));
  }

  if (obj !== null && typeof obj === 'object') {
    return Object.fromEntries(
      Object.entries(obj).map(([key, value]) => [key, replaceHardcodedValues(value, region, accountId, key, isInFnJoin)])
    );
  }

  return obj;
};

const fixFnJoinStrings = (obj, parentKey = '', inFnJoin = false, grandparentKey = '') => {
  if (typeof obj === 'string' && inFnJoin) {
    const parts = [];
    let current = obj;
    const patterns = [
      { pattern: '${AWS::Region}', ref: 'AWS::Region' },
      { pattern: '${AWS::AccountId}', ref: 'AWS::AccountId' },
    ];

    while (current) {
      let earliest = { idx: -1, pattern: null };
      for (const p of patterns) {
        const idx = current.indexOf(p.pattern);
        if (idx >= 0 && (earliest.idx < 0 || idx < earliest.idx)) {
          earliest = { idx, ...p };
        }
      }

      if (earliest.idx < 0) {
        parts.push(current);
        break;
      }

      if (earliest.idx > 0) parts.push(current.substring(0, earliest.idx));
      parts.push({ Ref: earliest.ref });
      current = current.substring(earliest.idx + earliest.pattern.length);
    }

    return parts.length > 1 ? parts : obj;
  }

  if (Array.isArray(obj)) {
    const mapped = obj.map((item) => fixFnJoinStrings(item, parentKey, inFnJoin, grandparentKey));
    return inFnJoin ? mapped.flat() : mapped;
  }

  if (obj !== null && typeof obj === 'object') {
    const result = {};
    for (const [key, value] of Object.entries(obj)) {
      if (key === 'Fn::Join' && Array.isArray(value) && value.length === 2) {
        result[key] = [value[0], fixFnJoinStrings(value[1], key, true, parentKey)];
      } else if (key === 'Value' && grandparentKey === 'Outputs') {
        if (typeof value === 'string' && value.includes('${AWS::')) {
          result[key] = { 'Fn::Sub': value };
        } else if (Array.isArray(value)) {
          result[key] = { 'Fn::Join': ['', value] };
        } else {
          result[key] = fixFnJoinStrings(value, key, false, parentKey);
        }
      } else {
        result[key] = fixFnJoinStrings(value, key, false, parentKey);
      }
    }
    return result;
  }

  return obj;
};

const removeIntrinsicDefaults = (template) => {
  for (const param of Object.values(template.Parameters)) {
    if (param.Default && typeof param.Default === 'object') delete param.Default;
  }
};

/** Put back every string Description of `source` (template, Parameters, Outputs) into `target`. */
const restoreStringDescriptions = (source, target) => {
  if (typeof source.Description === 'string') target.Description = source.Description;
  for (const section of ['Parameters', 'Outputs']) {
    for (const [name, entry] of Object.entries(source[section] ?? {})) {
      const restored = target[section]?.[name];
      if (typeof entry?.Description === 'string' && restored) restored.Description = entry.Description;
    }
  }
};

// ─────────────────────────────────────────────────────────────────────────────
// Main
// ─────────────────────────────────────────────────────────────────────────────

const processStack = async (stackName, basePath, templatesOutDir) => {
  console.log(`\nConverting template for stack: ${stackName}`);
  const assetsOutDir = resolve(basePath, '..', 'Workshop', 'assets', stackName);

  const template = await readJSON(join(basePath, `${stackName}.template.json`));
  const assets = await readJSON(join(basePath, `${stackName}.assets.json`));

  if (!template || !assets) {
    console.error(`Failed to load template or assets for ${stackName}; skipping`);
    return false;
  }

  await cleanDir(assetsOutDir);
  await processFileAssets(assets, basePath, assetsOutDir);

  cleanTemplateMetadata(template);
  addAssetParameters(template);
  updateLambdaS3References(template);
  updateIAMPolicies(template);
  updateBucketDeployment(template);

  const { region, account } = detectRegionAndAccount(JSON.stringify(template));
  if (region && account) {
    console.log(`Detected region: ${region}, account: ${account}`);
  }

  // Taken before any rewrite, so restoring them never depends on the rewrites leaving `template` untouched.
  const synthesized = structuredClone({ Description: template.Description, Parameters: template.Parameters, Outputs: template.Outputs });
  let finalTemplate = region || account ? replaceHardcodedValues(template, region, account) : template;
  finalTemplate = fixFnJoinStrings(finalTemplate);
  removeIntrinsicDefaults(finalTemplate);
  compactTemplate(finalTemplate); // lossless, under CloudFormation's template limit (compact-template.mjs)
  // CloudFormation accepts only a literal string as a Description ("Every Description member must be a string"):
  // the template's own, and each Parameter's and Output's. The region/account rewrite above must not turn one into
  // an Fn::Sub, so they are restored as synthesized.
  restoreStringDescriptions(synthesized, finalTemplate);

  const outPath = resolve(templatesOutDir, `${stackName}.json`);
  return writeTemplate(finalTemplate, outPath, stackName);
};

const main = async () => {
  const stackNames = process.argv.slice(2);
  if (!stackNames.length) {
    console.error('Usage: node scripts/convert-template.mjs <stack1> [stack2] [stack3] ...');
    process.exit(1);
  }

  const currentDir = process.cwd();
  const basePath = resolve(currentDir, 'cdk.out');
  const templatesOutDir = resolve(currentDir, 'Workshop', 'static', 'cfn');

  if (!existsSync(templatesOutDir)) await ensureDir(templatesOutDir);

  const results = await Promise.all(stackNames.map((name) => processStack(name, basePath, templatesOutDir)));
  const success = results.filter(Boolean).length;

  console.log(`\nCompleted: ${success}/${stackNames.length} stacks converted`);
  if (success < stackNames.length) process.exit(1);
  const unmatched = await unmatchedImports(stackNames, templatesOutDir);
  if (unmatched.length > 0) {
    console.error(`✗ imports no converted stack exports (the deploy would fail): ${unmatched.join(', ')}`);
    process.exit(1);
  }
};

/** Every value an `Fn::ImportValue` names in `node` (a literal name; a computed one is reported as such). */
const importedNames = (node, found = []) => {
  if (Array.isArray(node)) node.forEach((item) => importedNames(item, found));
  else if (node !== null && typeof node === 'object') {
    for (const [key, value] of Object.entries(node)) {
      if (key === 'Fn::ImportValue') found.push(typeof value === 'string' ? value : `<computed ${JSON.stringify(value)}>`);
      else importedNames(value, found);
    }
  }
  return found;
};

/**
 * The imports of the converted templates that name one of the converted stacks (`<Stack>:…`, a CDK cross-stack
 * export) but match none of its exports: a rename that missed one side, or an import turned into an Fn::Sub, which
 * fails the Workshop deploy at that stack. An import of a stack not converted in this run is not judged.
 */
const unmatchedImports = async (stackNames, dir) => {
  const templates = await Promise.all(stackNames.map((name) => readJSON(resolve(dir, `${name}.json`))));
  const exported = new Set(templates.flatMap((t) => Object.values(t?.Outputs ?? {}).map((o) => o?.Export?.Name))
    .filter((name) => typeof name === 'string'));
  const ours = (name) => name.startsWith('<computed') || stackNames.includes(name.split(':')[0]);
  return [...new Set(templates.flatMap((t) => importedNames(t?.Resources ?? {}).concat(importedNames(t?.Outputs ?? {}))))]
    .filter((name) => ours(name) && !exported.has(name));
};

main();

