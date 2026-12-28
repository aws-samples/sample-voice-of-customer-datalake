/**
 * Lossless compaction of a Workshop Studio template (scripts/convert-template.mjs runs it last, on the workshop
 * artifacts only; the CDK app's own templates never pass here). CloudFormation refuses a template over 1,000,000
 * bytes, and every rewrite below means exactly the same to CloudFormation:
 *
 * - An `Fn::Join` whose parts are literals, `Ref`s of resources, parameters or the string pseudo parameters, or
 *   `Fn::GetAtt` of a plain attribute, is one `Fn::Sub` string (`${X}`, `${X.Attr}`, a literal `${` escaped as `${!`);
 *   a part that a Sub string cannot name inline (an `Fn::ImportValue`, say) becomes a variable of the Sub's map. The
 *   rewrite is kept only when it is shorter. A Join of literals only is the literal it makes.
 * - An `Fn::Sub` whose variables are all such `Ref`s or `Fn::GetAtt`s names them inline, in its string form.
 * - A `DependsOn` entry the resource's own properties already reference (`Ref`, `Fn::GetAtt`, `${X}` of an
 *   `Fn::Sub`, outside any `Fn::If`) is implied by CloudFormation and dropped, as is a repeated entry.
 * - `DeletionPolicy` / `UpdateReplacePolicy` `Delete`, CloudFormation's default, is dropped (never on the types whose
 *   default is `Snapshot`).
 * - The CDK's cross-stack exports (`<Stack>:ExportsOutput…`, the plumbing between the five stacks, read by nothing
 *   else) get short names: `<Stack>:x` and a hash of the old name, so each stack converts alone and still matches the
 *   imports of the others. The Output that holds the export is renamed alike.
 * - Template-level `Metadata` other than `AWS::CloudFormation::Interface` (the parameters' console layout) goes.
 *
 * Only Resources and Outputs are rewritten (never Conditions, Rules, Parameters or Mappings), and never a
 * Description: the converter restores the template's, the Parameters' and the Outputs' as synthesized.
 */
import { createHash } from 'node:crypto';

/** The pseudo parameters a Sub string may name (`AWS::NoValue` and the list-valued `AWS::NotificationARNs` cannot). */
const SUB_PSEUDO = new Set(['AWS::AccountId', 'AWS::Partition', 'AWS::Region', 'AWS::StackId', 'AWS::StackName', 'AWS::URLSuffix']);
/** The intrinsics a Sub variable's value may be (CloudFormation's Fn::Sub reference), leaving out Fn::If. */
const SUB_VARIABLE_FUNCTIONS = new Set(['Fn::Base64', 'Fn::FindInMap', 'Fn::GetAtt', 'Fn::ImportValue', 'Fn::Join', 'Fn::Select', 'Fn::Sub', 'Ref']);
/** The resource types whose DeletionPolicy / UpdateReplacePolicy may default to Snapshot: their `Delete` stays. */
const SNAPSHOT_DEFAULT_PREFIXES = ['AWS::RDS::', 'AWS::Neptune::', 'AWS::DocDB::', 'AWS::Redshift::', 'AWS::EC2::Volume', 'AWS::ElastiCache::'];
const LOGICAL_ID = /^[A-Za-z0-9]+$/;
const ATTRIBUTE = /^[A-Za-z0-9]+$/;
const CDK_EXPORT = /^([A-Za-z0-9-]+):ExportsOutput[A-Za-z0-9]+$/;

const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const onlyKey = (value) => (isObject(value) && Object.keys(value).length === 1 ? Object.keys(value)[0] : undefined);

// A Sub string as CloudFormation reads it: literal text, and `${name}` substitutions (`${!x}` is the literal `${x}`).
// Tokens: `{ text }` or `{ name }`, adjacent texts merged.
const pushText = (tokens, text) => {
  if (text === '') return;
  const last = tokens.at(-1);
  if (last && 'text' in last) last.text += text;
  else tokens.push({ text });
};

/** The tokens of a Sub string (an unclosed `${` is literal text, as CloudFormation leaves it). */
function decodeSub(source) {
  const tokens = [];
  let index = 0;
  while (index < source.length) {
    const open = source.indexOf('${', index);
    if (open < 0) { pushText(tokens, source.slice(index)); break; }
    pushText(tokens, source.slice(index, open));
    if (source[open + 2] === '!') { pushText(tokens, '${'); index = open + 3; continue; }
    const close = source.indexOf('}', open);
    if (close < 0) { pushText(tokens, source.slice(open)); break; }
    tokens.push({ name: source.slice(open + 2, close) });
    index = close + 1;
  }
  return tokens;
}

const encodeSub = (tokens) => tokens.map((token) => ('name' in token ? `\${${token.name}}` : token.text.replaceAll('${', '${!'))).join('');

/** The tokens naming `part` in a Sub string, or undefined when a Sub string cannot name it inline. */
function inlineTokens(part, names) {
  if (typeof part === 'string') return [{ text: part }];
  const key = onlyKey(part);
  if (key === 'Ref' && typeof part.Ref === 'string') {
    const name = part.Ref;
    return SUB_PSEUDO.has(name) || names.inlineable(name) ? [{ name }] : undefined;
  }
  if (key === 'Fn::GetAtt' && Array.isArray(part['Fn::GetAtt']) && part['Fn::GetAtt'].length === 2) {
    const [id, attribute] = part['Fn::GetAtt'];
    const plain = typeof id === 'string' && typeof attribute === 'string' && LOGICAL_ID.test(id) && ATTRIBUTE.test(attribute);
    return plain && names.resource(id) ? [{ name: `${id}.${attribute}` }] : undefined;
  }
  if (key === 'Fn::Sub' && typeof part['Fn::Sub'] === 'string') return decodeSub(part['Fn::Sub']);
  return undefined;
}

/** `tokens` as a Sub string, or undefined unless CloudFormation would read it back as exactly these tokens. */
function encodeExactly(tokens) {
  const merged = [];
  for (const token of tokens) {
    if ('text' in token) pushText(merged, token.text);
    else merged.push({ ...token });
  }
  const text = encodeSub(merged);
  return JSON.stringify(decodeSub(text)) === JSON.stringify(merged) ? text : undefined;
}

/** `Fn::Join [delimiter, parts]` as an Fn::Sub (or a literal), or undefined when it cannot be one exactly. */
function joinAsSub(join, names) {
  if (!Array.isArray(join) || join.length !== 2 || typeof join[0] !== 'string' || !Array.isArray(join[1])) return undefined;
  const [delimiter, parts] = join;
  if (parts.every((part) => typeof part === 'string')) return parts.join(delimiter);
  const variables = {};
  const tokens = [];
  for (const [index, part] of parts.entries()) {
    if (index > 0) tokens.push({ text: delimiter });
    const inline = inlineTokens(part, names);
    if (inline !== undefined) { tokens.push(...inline); continue; }
    if (!SUB_VARIABLE_FUNCTIONS.has(onlyKey(part) ?? '')) return undefined;
    const variable = names.freeVariable(Object.keys(variables).length);
    variables[variable] = part;
    tokens.push({ name: variable });
  }
  const text = encodeExactly(tokens);
  if (text === undefined) return undefined;
  return Object.keys(variables).length > 0 ? { 'Fn::Sub': [text, variables] } : { 'Fn::Sub': text };
}

/** `Fn::Sub [text, variables]` in its string form, when every variable is a Ref or GetAtt it can name inline. */
function subInline(sub, names) {
  if (!Array.isArray(sub) || sub.length !== 2 || typeof sub[0] !== 'string' || !isObject(sub[1])) return undefined;
  const inlined = {};
  for (const [variable, value] of Object.entries(sub[1])) {
    const tokens = typeof value === 'string' ? undefined : inlineTokens(value, names);
    if (tokens?.length !== 1 || !('name' in tokens[0])) return undefined;
    inlined[variable] = tokens[0];
  }
  const text = encodeExactly(decodeSub(sub[0]).map((token) => ('name' in token && inlined[token.name]) || token));
  return text === undefined ? undefined : { 'Fn::Sub': text };
}

const shorter = (candidate, original) => candidate !== undefined && JSON.stringify(candidate).length < JSON.stringify(original).length;

/** Rewrite every intrinsic below `node`, bottom-up. */
function compactNode(node, names) {
  if (Array.isArray(node)) return node.map((item) => compactNode(item, names));
  if (!isObject(node)) return node;
  const out = Object.fromEntries(Object.entries(node).map(([key, value]) =>
    [key, key === 'Description' ? value : compactNode(value, names)]));
  const key = onlyKey(out);
  const candidate = key === 'Fn::Join' ? joinAsSub(out[key], names) : key === 'Fn::Sub' ? subInline(out[key], names) : undefined;
  return shorter(candidate, out) ? candidate : out;
}

/** The logical ids `node` references for CloudFormation's implicit dependencies, outside any Fn::If. */
function referencedIds(node, found = new Set()) {
  if (Array.isArray(node)) { node.forEach((item) => referencedIds(item, found)); return found; }
  if (!isObject(node)) return found;
  for (const [key, value] of Object.entries(node)) {
    if (key === 'Fn::If') continue;
    if (key === 'Ref' && typeof value === 'string') found.add(value);
    if (key === 'Fn::GetAtt' && Array.isArray(value) && typeof value[0] === 'string') found.add(value[0]);
    if (key === 'Fn::Sub') subReferences(value).forEach((id) => found.add(id));
    referencedIds(value, found);
  }
  return found;
}

/** The names `${X}` / `${X.Attr}` of a Sub's string that are not its own variables. */
function subReferences(sub) {
  const [text, variables] = Array.isArray(sub) ? sub : [sub, {}];
  if (typeof text !== 'string') return [];
  const own = new Set(Object.keys(isObject(variables) ? variables : {}));
  return [...text.matchAll(/\$\{([^!}][^}]*)\}/g)].map((match) => match[1].split('.')[0]).filter((name) => !own.has(name));
}

function compactDependsOn(resource) {
  if (resource.DependsOn === undefined) return;
  const implied = referencedIds(resource.Properties ?? {});
  const kept = [...new Set([resource.DependsOn].flat())].filter((id) => !implied.has(id));
  if (kept.length === 0) delete resource.DependsOn;
  else resource.DependsOn = kept.length === 1 ? kept[0] : kept;
}

function dropDefaultPolicies(resource) {
  if (SNAPSHOT_DEFAULT_PREFIXES.some((prefix) => String(resource.Type).startsWith(prefix))) return;
  // Both or neither: one `Delete` beside a `Retain` stays, as cfn-lint W3011 asks (the pair reads as one decision).
  if (resource.DeletionPolicy === 'Delete' && resource.UpdateReplacePolicy === 'Delete') {
    delete resource.DeletionPolicy;
    delete resource.UpdateReplacePolicy;
  }
}

/** A CDK cross-stack export's short name: its stack, then a hash of the whole name. */
export const shortExportName = (name) => {
  const match = CDK_EXPORT.exec(name);
  return match ? `${match[1]}:x${createHash('sha256').update(name).digest('base64url').replaceAll(/[-_]/g, '').slice(0, 10)}` : name;
};

/** Rename every CDK export and import of `node` (strings only: a computed name is left as it is). */
function renameImports(node) {
  if (Array.isArray(node)) return node.map(renameImports);
  if (!isObject(node)) return node;
  return Object.fromEntries(Object.entries(node).map(([key, value]) =>
    [key, key === 'Fn::ImportValue' && typeof value === 'string' ? shortExportName(value) : renameImports(value)]));
}

function renameExports(outputs) {
  const renamed = {};
  for (const [id, output] of Object.entries(outputs)) {
    const name = output.Export?.Name;
    const short = typeof name === 'string' ? shortExportName(name) : name;
    if (short === name) { renamed[id] = output; continue; }
    const outputId = short.slice(short.indexOf(':') + 1);
    if (renamed[outputId] || outputs[outputId]) throw new Error(`export output id ${outputId} taken twice`);
    renamed[outputId] = { ...output, Export: { ...output.Export, Name: short } };
  }
  return renamed;
}

/** The names the Sub rewrites may use: the template's resources and parameters, and fresh variable names. */
function namesOf(template) {
  const resources = new Set(Object.keys(template.Resources ?? {}));
  const parameters = template.Parameters ?? {};
  const taken = new Set([...resources, ...Object.keys(parameters)]);
  const scalarParameter = (name) => typeof parameters[name]?.Type === 'string' && !/List|CommaDelimited/.test(parameters[name].Type);
  return {
    resource: (id) => resources.has(id),
    inlineable: (name) => LOGICAL_ID.test(name) && (resources.has(name) || scalarParameter(name)),
    freeVariable: (index) => {
      let suffix = index;
      while (taken.has(`v${suffix}`)) suffix += 1000;
      return `v${suffix}`;
    },
  };
}

/** Compact `template` in place (see the module comment); returns it. */
export function compactTemplate(template) {
  const names = namesOf(template);
  for (const [id, resource] of Object.entries(template.Resources ?? {})) {
    const compacted = renameImports(compactNode(resource, names));
    compactDependsOn(compacted);
    dropDefaultPolicies(compacted);
    template.Resources[id] = compacted;
  }
  if (template.Outputs) template.Outputs = renameExports(renameImports(compactNode(template.Outputs, names)));
  if (isObject(template.Metadata)) {
    const kept = Object.fromEntries(Object.entries(template.Metadata).filter(([key]) => key === 'AWS::CloudFormation::Interface'));
    if (Object.keys(kept).length > 0) template.Metadata = kept;
    else delete template.Metadata;
  }
  return template;
}
