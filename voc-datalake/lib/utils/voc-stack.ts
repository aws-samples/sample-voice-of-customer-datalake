import * as cdk from 'aws-cdk-lib';
import { Construct } from 'constructs';

import { dataProtectionOf } from './data-protection';
import { DeploymentNaming } from './naming';

/**
 * Props shared by every stack in the app.
 *
 * `deploymentPrefix` is what makes two independent copies of the platform able
 * to share one account and region. It travels as a TYPED PROP, read once from
 * CDK context in bin/voc-datalake.ts, exactly like `pluginStatus`,
 * `enableWebSearch` and `frontendDomain` — deliberately not as module-level
 * mutable state with a setter, which would be order-dependent and would
 * silently mix prefixed and unprefixed names for any stack constructed before
 * the setter ran.
 */
export interface VocStackProps extends cdk.StackProps {
  /**
   * Optional per-deployment prefix applied to every generated physical name.
   * Omit it (the default) and names are byte-identical to the ones this repo
   * has always deployed. Validate the raw context value with
   * `validateDeploymentPrefix()` before passing it here.
   */
  deploymentPrefix?: string;
}

/** The aggregates table's base name (VocCoreStack): its physical name is also the deployment's name in metrics. */
export const AGGREGATES_TABLE_BASE_NAME = 'voc-aggregates';

/**
 * Base class for the VoC stacks: gives every stack the same prefix-aware
 * naming, so a new resource added anywhere inherits deployment isolation
 * instead of having to remember it.
 */
export class VocStack extends cdk.Stack {
  private readonly naming: DeploymentNaming;

  constructor(scope: Construct, id: string, props: VocStackProps) {
    super(scope, id, props);
    this.naming = new DeploymentNaming(this, props.deploymentPrefix);
    // A protected (production) deployment cannot be deleted by one `cdk destroy` or console click (OPS-9):
    // the operator turns termination protection off first, on purpose (docs/deployment.md).
    if (dataProtectionOf(this).deletionProtection === true) this.terminationProtection = true;
  }

  /** The prefix in force, or `undefined` for an unprefixed deployment. */
  protected get deploymentPrefix(): string | undefined {
    return this.naming.deploymentPrefix;
  }

  /**
   * The deployment's name in its metrics and alarms (8.00.00): the aggregates table's physical name, which every
   * function naming the table already carries (`AGGREGATES_TABLE`) and lambda/shared/model_pick.py `deployment_of`
   * reads; lib/utils/deployment-metric-env.ts hands it to the other Powertools functions as `VOC_DEPLOYMENT`. Not
   * registered for the length check: VocCoreStack's table registers that name.
   */
  get metricsDeploymentName(): string {
    return this.naming.uniqueNamePattern(AGGREGATES_TABLE_BASE_NAME);
  }

  /**
   * Physical resource name: `[prefix-]base-<account>-<region>`.
   * Registers the name for the synth-time length check.
   */
  protected uniqueName(baseName: string): string {
    return this.naming.uniqueName(baseName);
  }

  /**
   * Physical name for a resource whose name must be a single DNS label — an S3
   * bucket, or the Cognito hosted-UI domain prefix. Same shape as
   * {@link uniqueName}, held to 63 characters rather than 64.
   *
   * Distinct from `uniqueName()` because that one character is real and nothing
   * about the base name reveals which limit applies: `voc-access-logs` reaches
   * exactly 64 with a 20-character prefix in the widest region, which a
   * 64-character guard would wave through and S3 would reject at deploy.
   */
  protected uniqueDnsName(baseName: string): string {
    return this.naming.uniqueDnsName(baseName);
  }

  /**
   * A name pattern handed to a Lambda as an environment variable, e.g.
   * `voc-ingestor-{source}-<account>-<region>`. Not a resource name, so it is
   * excluded from the length check — the concrete resources it describes are
   * registered where they are created.
   */
  protected uniqueNamePattern(baseNameTemplate: string): string {
    return this.naming.uniqueNamePattern(baseNameTemplate);
  }

  /**
   * Namespace a bare name that is not a `uniqueName()`: CloudFormation export
   * names and the wildcard ARNs that must not reach into the other deployment.
   */
  protected prefixed(name: string): string {
    return this.naming.prefixed(name);
  }

  /**
   * Lambda environment entries that exist ONLY on a prefixed deployment.
   *
   * `lambda/api/integrations_handler.py` rebuilds per-plugin resource names at
   * runtime. Its existing `{base}-{DEPLOY_ACCOUNT_ID}-{DEPLOY_REGION}` derivation is
   * exactly right with no prefix and wrong with one, so CDK hands down the
   * resolved PATTERN — but only when it would differ, because adding an
   * environment variable unconditionally would change the template of every
   * existing deployment, and "no prefix means byte-identical" is the invariant
   * that makes this whole change safe to merge (lib/app-baseline.test.ts).
   *
   * The handler therefore never learns that prefixes exist: it prefers a
   * pattern when given one and keeps its own derivation otherwise.
   */
  protected prefixOnlyEnv(entries: Record<string, string>): Record<string, string> {
    return this.deploymentPrefix ? entries : {};
  }
}
