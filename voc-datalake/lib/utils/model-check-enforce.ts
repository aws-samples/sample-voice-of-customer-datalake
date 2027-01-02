/**
 * `-c modelCheckEnforce=false`: the model check's escape hatch for a wrong lasting verdict.
 * The check still runs and shows (lambda/shared/model_check.py); with the switch off, no call and no
 * picker reads it (lambda/shared/model_config.py `check_enforced`), and `GET /settings/model` says `model_check.enforced: false`
 * (the AI models page's words for it come in its page part).
 *
 * On by default: nothing is set, so the templates of a deployment that leaves it alone do not move. Off: every Lambda
 * gets `MODEL_CHECK_ENFORCE=false`, as the inference scope's env reaches every Lambda (inference-scope.ts), since any
 * function may resolve a model. A value that is neither a boolean nor "true"/"false" fails the synth by name
 * (context-flag.ts, the one boolean-flag parser).
 */
import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import type { IConstruct } from 'constructs';

import { booleanContextFlag } from './context-flag';

const MODEL_CHECK_ENFORCE_CONTEXT_KEY = 'modelCheckEnforce';
/** The env lambda/shared/model_config.py reads (`MODEL_CHECK_ENFORCE_ENV`). */
export const MODEL_CHECK_ENFORCE_ENV = 'MODEL_CHECK_ENFORCE';

/** Whether the model check is enforced, from the context value (absent: enforced). */
export function parseModelCheckEnforce(raw: unknown): boolean {
  return booleanContextFlag(raw, MODEL_CHECK_ENFORCE_CONTEXT_KEY, true, `Use -c ${MODEL_CHECK_ENFORCE_CONTEXT_KEY}=true|false.`);
}

class ModelCheckEnforceAspect implements cdk.IAspect {
  visit(node: IConstruct): void {
    if (node instanceof lambda.Function) node.addEnvironment(MODEL_CHECK_ENFORCE_ENV, 'false');
  }
}

/** With `-c modelCheckEnforce=false`, `MODEL_CHECK_ENFORCE=false` on every Lambda under `scope`; else nothing. */
export function applyModelCheckEnforceEnv(scope: IConstruct): void {
  if (parseModelCheckEnforce(scope.node.tryGetContext(MODEL_CHECK_ENFORCE_CONTEXT_KEY))) return;
  cdk.Aspects.of(scope).add(new ModelCheckEnforceAspect());
}
