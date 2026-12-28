/**
 * @fileoverview A server constant read as text, for the lockstep specs that pin a SPA value against the Python that
 * writes it: the right-hand side of `NAME: Final[...] = <value>` in a module under `lambda/`, followed to the
 * module that holds the value when this one imports the name (`from shared.status_words import PENDING`) or binds
 * it to another (`HOSTS: Final = WEB_HOSTS`). So a value held once on the server is found wherever it is held.
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

const LAMBDA = join(import.meta.dirname, '../../../lambda')
/** How many imports or aliases to follow before giving up (a cycle would otherwise never end). */
const MAX_HOPS = 5
const IDENTIFIER = /^[A-Za-z_]\w*$/

/**
 * The text of `name`'s value in `module` (a dotted module path under lambda/, as Python imports it), or undefined when
 * the module neither binds nor imports it.
 */
export function pythonConstant(module: string, name: string): string | undefined {
  return follow(module, name, 0)
}

function follow(module: string, name: string, hops: number): string | undefined {
  if (hops > MAX_HOPS) return undefined
  const source = readFileSync(join(LAMBDA, `${module.replaceAll('.', '/')}.py`), 'utf8')
  const assigned = new RegExp(`^${name}: Final(?:\\[[^\\n=]*\\])? = (.+)$`, 'm').exec(source)?.[1]
  if (assigned !== undefined && !IDENTIFIER.test(assigned)) return assigned
  const target = assigned ?? name
  // `from x import A, B` or a parenthesised list over several lines.
  const from = new RegExp(`^from (\\S+) import (?:\\([^)]*|[^\\n]*)\\b${target}\\b`, 'm').exec(source)?.[1]
  return from === undefined ? undefined : follow(from, target, hops + 1)
}
