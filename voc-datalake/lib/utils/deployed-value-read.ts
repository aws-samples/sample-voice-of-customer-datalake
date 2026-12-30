/**
 * The judgement of one read of a deployed record that holds a value (an SSM parameter VocCoreStack writes, read back
 * by bin/ before any stack is built through lib/utils/deployed-record-read.ts): the engineering agents' workspace
 * (engineering-workspace-record.ts) and voc-projects' TTL (projects-ttl-detect.ts, 8.00.00) read theirs the same way.
 *
 * Only the deployment's own answer is trusted: its value, or its "not found". Every other read stops the synth, its
 * words naming the parameter, what it holds and why the synth reads it: no usable credentials for the app while the
 * CDK CLI has the deployment's account, a failed read (by cause), an answer from another account, and a "not found"
 * from an account nothing confirms as the deployment's (closed: an unknown answer is never taken for "not deployed").
 */
import { deploymentOf } from './context-record';
import { SET_PROFILE, type DeployedRead } from './workspaces-native';

/** What a refusal says of the parameter: `subject`, what it holds ("the engineering agents' workspace as deployed"),
 *  and `reason`, why a synth reads it ("A synth reads it to …"). */
export interface DeployedValueWords {
  readonly subject: string;
  readonly reason: string;
}

/** Where the read was made: the deployment's prefix and the parameter's name. */
export interface DeployedValueWhere {
  readonly prefix: string | undefined;
  readonly parameterName: string;
}

function refusal(where: DeployedValueWhere, words: DeployedValueWords, what: string, remedy: string): string {
  return `The read of SSM parameter ${where.parameterName}, ${words.subject} for ${deploymentOf(where.prefix)}, ` +
    `${what}. ${words.reason}, so it stops here: ${remedy}, then synthesize again.`;
}

const FAILURE_REMEDIES = {
  denied: `the app's credentials are another account's (${SET_PROFILE}), or they lack ssm:GetParameter on it`,
  credentials: `the app's own credentials were refused or could not be obtained: refresh them, or ${SET_PROFILE}`,
  other: 'retry once the error has passed (a throttle, the network)',
};

/** The value `read` found, or undefined for the deployment's own "not found"; throws for every read it cannot trust. */
export function trustedDeployedValue(read: DeployedRead, where: DeployedValueWhere,
  words: DeployedValueWords): string | undefined {
  if (read.kind === 'no-credentials') {
    throw new Error(refusal(where, words, "could not run: the app's own AWS SDK found no usable credentials while " +
      "the CDK CLI has the deployment's account", SET_PROFILE));
  }
  if (read.kind === 'failed') {
    throw new Error(refusal(where, words, `failed: ${read.error}`, FAILURE_REMEDIES[read.cause]));
  }
  if (read.account === 'other') {
    throw new Error(refusal(where, words, "was answered by another account than the deployment's", SET_PROFILE));
  }
  if (read.kind === 'not-found') {
    if (read.account === 'deployment') return undefined;
    throw new Error(refusal(where, words, "found nothing, and nothing confirms the answering account as the " +
      `deployment's (the CDK bootstrap's version parameter was ${read.account === 'unbootstrapped' ? 'not there' :
        'not readable'})`, "bootstrap the account with npm run cdk:bootstrap, or point the app's credentials at the " +
      "deployment's account (AWS_PROFILE; the CDK CLI's --profile is not passed to the app)"));
  }
  return read.value;
}
