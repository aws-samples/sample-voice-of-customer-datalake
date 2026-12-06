/**
 * How scripts/dev-with-mock.mjs starts `npm <args>` in the frontend: the command, its arguments and the spawn
 * options, from the platform and environment it is given (pure, so it is tested without starting anything).
 *
 * Node refuses to spawn a .cmd or .bat file without a shell on Windows (CVE-2024-27980, `spawn EINVAL`). Under
 * `npm run`, npm sets `npm_execpath` to its own CLI (`npm-cli.js`), so that CLI runs with the running Node and no
 * shell, on every platform. Otherwise (the script run with `node`, or by another package manager, whose own CLI or
 * binary `npm_execpath` then names) `npm` is started by name: on Windows `npm.cmd` through cmd.exe, as one command
 * line (an argument array with a shell is deprecated, DEP0190), each argument with a space quoted and one that cmd.exe
 * would read as an operator refused; elsewhere `npm` with no shell, its arguments as they are.
 */
const NPM_CLI = /^npm-cli\.[cm]?js$/
/** Characters cmd.exe reads as operators, expansions or quotes, even inside double quotes, or as the line's end. */
const CMD_SPECIAL = /["&|<>^%!\r\n]/

/**
 * One argument for a cmd.exe command line: as it is, or in double quotes when it holds whitespace or is empty. In
 * quotes, the backslashes that end it are doubled, since node.exe reads `\"` as a literal quote (`"C:\a b\"` would
 * swallow the arguments after it); a quote inside is refused above, so no other backslash needs it.
 */
function cmdArgument(arg) {
  if (CMD_SPECIAL.test(arg)) {
    throw new Error(`[dev] the argument ${JSON.stringify(arg)} cannot be passed through cmd.exe: run \`npm run dev\` instead`)
  }
  return /\s/.test(arg) || arg === '' ? `"${arg.replace(/(\\+)$/, '$1$1')}"` : arg
}

/**
 * @param {{ platform: string, env: Record<string, string | undefined>, execPath: string, args: string[] }} input
 * @returns {{ command: string, args: string[], options: { shell: boolean } }}
 */
export function npmSpawn({ platform, env, execPath, args }) {
  const npmCli = env.npm_execpath
  // Its file name on either platform's separators (the path may be Windows' while the tests run elsewhere).
  if (npmCli && NPM_CLI.test(npmCli.split(/[\\/]/).pop())) {
    return { command: execPath, args: [npmCli, ...args], options: { shell: false } }
  }
  if (platform === 'win32') {
    return { command: ['npm.cmd', ...args.map(cmdArgument)].join(' '), args: [], options: { shell: true } }
  }
  return { command: 'npm', args: [...args], options: { shell: false } }
}

/**
 * The bookkeeping of `npm run dev`'s two children: the FIRST outcome decides the exit code, and the exit of a child
 * this script stopped itself is neither logged nor counted (on Windows `taskkill /F` ends it with code 1 and no
 * signal, which would otherwise read as a failure and replace a clean exit).
 */
export function exitTracker() {
  /** @type {WeakSet<object>} */
  const stopped = new WeakSet()
  /** @type {number | null} */
  let first = null
  return {
    /** Remember that `child` is being stopped by this script. */
    markStopped(child) { stopped.add(child) },
    /** The exit code to keep: the first one settled wins. */
    settle(code) {
      if (first === null) first = code
      return first
    },
    /**
     * How to treat `child`'s exit: `ours` when this script stopped it (ignore it), `failed` when it ended on its own
     * with a non-zero code.
     * @returns {{ ours: boolean, failed: boolean }}
     */
    exitOf(child, code, signal) {
      if (stopped.has(child)) return { ours: true, failed: false }
      return { ours: false, failed: signal === null && code !== 0 }
    },
  }
}

/**
 * How to stop a child and everything it started, when the other one exits on its own. Elsewhere `child.kill()` is
 * enough: npm forwards SIGTERM to the script it runs. On Windows `kill()` ends only the direct child (npm-cli.js's
 * node, or cmd.exe on the fallback) and the mock or Vite that npm started keeps running, so the whole tree is ended
 * with `taskkill /T /F`. Ctrl+C needs neither: the console signals every process attached to it.
 *
 * @param {{ platform: string, pid: number | undefined }} input
 * @returns {{ command: string, args: string[] } | null} the command to run, or null to use `child.kill('SIGTERM')`
 */
export function treeStop({ platform, pid }) {
  if (platform !== 'win32' || !Number.isInteger(pid) || pid <= 0) return null
  return { command: 'taskkill', args: ['/pid', String(pid), '/T', '/F'] }
}
