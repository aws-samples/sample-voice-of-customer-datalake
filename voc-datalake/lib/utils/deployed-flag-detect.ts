/**
 * A true/false switch bin/ resolves once, before any stack is built, when the operator gives none (8.00.00): what the
 * deployed record says, else whether the deployment exists. voc-projects' TTL (projects-ttl-detect.ts, G123) and the
 * retired secrets kept for an upgrade (retired-secrets.ts, the PR #606 review) read theirs the same way, with the
 * same two reads and the same trust:
 *
 *   - the deployed record (an SSM parameter VocCoreStack writes) says `true` or `false`: that (what the last deploy
 *     built);
 *   - no record, and VocCoreStack does not exist in the account and region: the switch's `onNew`;
 *   - no record, and VocCoreStack exists: its `onExisting`, with its info line when it has one.
 *
 * VocCoreStack's read is bin/'s one DescribeStacks (`onceStackReader`), shared with the region check and the projects'
 * switch. A run the CDK CLI does not run (the unit tests, the audit's synth, `npx ts-node bin/…`) reads nothing and
 * builds the switch's `withoutCli`, so their templates keep one shape; a CLI run with no account builds its
 * `withoutAccount`, and says so. Every read that cannot be trusted stops the synth (deployed-value-read.ts, coreStackExists): a
 * guess over a deployment that exists would build what it never asked for.
 */
import { deploymentOf } from './context-record';
import { trustedDeployedValue, type DeployedValueWords } from './deployed-value-read';
import { coreStackExists, coreStackName, type SwitchReaders } from './workspaces-native-detect';
import { bootstrapVersionParameterName } from './workspaces-native';

/** Where bin/ resolves it: the value given (undefined: none), the deployment, its account (undefined when the CDK CLI
 *  found none) and region, the bootstrap's qualifier context, and whether the CDK CLI runs it. */
export interface DeployedFlagResolution {
  readonly given: boolean | undefined;
  readonly prefix: string | undefined;
  readonly account: string | undefined;
  readonly region: string;
  readonly bootstrapQualifier: unknown;
  readonly viaCli: boolean;
}

/** One switch's rules: its context, its record, the words of its refusals, and what each situation builds. */
export interface DeployedFlagRules {
  readonly context: string;
  readonly parameterName: string;
  /** What the record holds, for a record that holds anything but true or false ("voc-projects' TTL as last deployed"). */
  readonly recordMeaning: string;
  readonly words: DeployedValueWords;
  /** What VocCoreStack's read decides, for a read that cannot be trusted ("to decide voc-projects' TTL (…)"). */
  readonly decides: string;
  readonly withoutCli: boolean;
  /** What a CLI run with no account builds (it reads nothing either). */
  readonly withoutAccount: boolean;
  readonly onNew: boolean;
  readonly onExisting: boolean;
  /** The info line of an existing deployment with no record, if it has one. */
  readonly existingNotice?: string;
}

/** What a CLI run with no account prints: the switch as it builds it, and how to decide it. */
function undetectedNote(rules: DeployedFlagRules, prefix: string | undefined): string {
  return `${rules.context} is ${rules.withoutAccount ? 'on' : 'off'} for this synth of ${deploymentOf(prefix)}: it was ` +
    `not detected, the CDK CLI having found no account (no credentials). Give -c ${rules.context}=true|false, or ` +
    'synthesize with credentials.';
}

/** The switch as built: `on`; `notice`, the info line for VocCoreStack; `note`, what to print. */
export interface ResolvedDeployedFlag {
  readonly on: boolean;
  readonly notice?: string;
  readonly note?: string;
}

/** The record's value: `"true"` or `"false"`; anything else stops the synth, naming the parameter. */
function recordedOn(value: string, rules: DeployedFlagRules): boolean {
  if (value === 'true' || value === 'false') return value === 'true';
  throw new Error(`Invalid SSM parameter ${rules.parameterName}: ${JSON.stringify(value)}. It holds "true" or "false" ` +
    `only, ${rules.recordMeaning}; give -c ${rules.context}=true|false to rewrite it.`);
}

/** The switch for the deployment, before any stack is built (the module comment). */
export async function resolveDeployedFlag(check: DeployedFlagResolution, rules: DeployedFlagRules,
  readers: SwitchReaders): Promise<ResolvedDeployedFlag> {
  if (check.given !== undefined) return { on: check.given };
  if (!check.viaCli) return { on: rules.withoutCli };
  const { account, prefix, region } = check;
  if (account === undefined) return { on: rules.withoutAccount, note: undetectedNote(rules, prefix) };
  const { parameterName } = rules;
  const request = { parameterName, region, account,
    bootstrapParameterName: bootstrapVersionParameterName(check.bootstrapQualifier) };
  const deployed = trustedDeployedValue(await readers.record(request), { prefix, parameterName }, rules.words);
  if (deployed !== undefined) return { on: recordedOn(deployed, rules) };
  const stackName = coreStackName(prefix);
  const purpose = { given: `no -c ${rules.context} and no deployed record of it`, decides: rules.decides };
  if (coreStackExists(await readers.stack({ stackName, region, account }), prefix, stackName, purpose)) {
    return rules.existingNotice === undefined ? { on: rules.onExisting }
      : { on: rules.onExisting, notice: rules.existingNotice };
  }
  return { on: rules.onNew };
}
