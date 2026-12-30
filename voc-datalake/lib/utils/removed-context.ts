/**
 * Context keys a release removed, refused at synth so that a deploy still passing one fails with a message instead of
 * deploying without what the key used to do. Applied to the whole app by app-aspects.ts (and so to every fixture).
 *
 * 8.00.00 removed `-c customModels` (7.65.00, the deployment's own Bedrock and imported models): the AI model picker
 * offers only the allowlisted serverless models (model-allowlist.ts, lambda/shared/model_config.py), and only those
 * the account can call. CHANGELOG.md 8.00.00 → Upgrade notes.
 */
import type { IConstruct } from 'constructs';

/** Each removed key with its release and what to do instead. */
const REMOVED_CONTEXT: Readonly<Record<string, string>> = {
  customModels: 'was removed in 8.00.00: the AI model picker offers only the allowlisted serverless Bedrock models '
    + '(Claude, OpenAI GPT) the account can call, and no imported or custom model. Drop -c customModels (and '
    + '"customModels" from cdk.context.json); a surface that picked a custom model uses its default '
    + '(CHANGELOG.md 8.00.00, Upgrade notes).',
};

/** Throws, naming every removed key `scope`'s context still passes, with what replaced it. */
export function refuseRemovedContext(scope: IConstruct): void {
  const passed = Object.keys(REMOVED_CONTEXT).filter((key) => scope.node.tryGetContext(key) !== undefined);
  if (passed.length > 0) {
    throw new Error(passed.map((key) => `-c ${key} ${REMOVED_CONTEXT[key]}`).join(' '));
  }
}
