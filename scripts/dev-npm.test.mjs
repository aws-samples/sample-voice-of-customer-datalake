// scripts/dev-npm.mjs: how `npm run dev` (scripts/dev-with-mock.mjs) starts npm in the frontend. Node refuses to spawn
// a .cmd or .bat file without a shell on Windows (CVE-2024-27980: `spawn EINVAL`), so under `npm run` (npm_execpath
// naming npm's own CLI) the script runs that CLI with the running Node, no shell, on every platform. Otherwise it starts
// `npm` by name: on Windows `npm.cmd` through cmd.exe, as one command line with each argument quoted (an argument cmd.exe
// would read as an operator is refused), elsewhere `npm` with no shell. Pure: the platform, the environment and Node's
// path are given, and nothing is spawned.
import assert from 'node:assert/strict'
import { describe, it } from 'node:test'

import { exitTracker, npmSpawn, treeStop } from './dev-npm.mjs'

const NODE = '/opt/node/bin/node'
const NPM_CLI = '/opt/node/lib/node_modules/npm/bin/npm-cli.js'
const WIN_NODE = 'C:\\Program Files\\nodejs\\node.exe'
const WIN_NPM_CLI = 'C:\\Program Files\\nodejs\\node_modules\\npm\\bin\\npm-cli.js'

describe('npmSpawn', () => {
  describe("under npm run (npm_execpath naming npm's CLI)", () => {
    it('runs npm-cli.js with the running Node on Windows, with no shell', () => {
      assert.deepEqual(
        npmSpawn({ platform: 'win32', env: { npm_execpath: WIN_NPM_CLI }, execPath: WIN_NODE, args: ['run', 'mock'] }),
        { command: WIN_NODE, args: [WIN_NPM_CLI, 'run', 'mock'], options: { shell: false } },
      )
    })

    it('does the same elsewhere', () => {
      assert.deepEqual(
        npmSpawn({ platform: 'linux', env: { npm_execpath: NPM_CLI }, execPath: NODE, args: ['run', 'dev', '--', '--port', '5191'] }),
        { command: NODE, args: [NPM_CLI, 'run', 'dev', '--', '--port', '5191'], options: { shell: false } },
      )
    })

    it("takes npm's CLI by any of its script names", () => {
      for (const cli of ['/x/npm/bin/npm-cli.cjs', '/x/npm/bin/npm-cli.mjs']) {
        assert.equal(npmSpawn({ platform: 'linux', env: { npm_execpath: cli }, execPath: NODE, args: [] }).command, NODE, cli)
      }
    })
  })

  describe('without npm_execpath, or with another tool in it (the script run with node, pnpm, yarn or bun)', () => {
    it('starts npm.cmd through cmd.exe on Windows, as one command line (an empty npm_execpath read as unset)', () => {
      for (const env of [{}, { npm_execpath: '' }]) {
        assert.deepEqual(
          npmSpawn({ platform: 'win32', env, execPath: WIN_NODE, args: ['run', 'mock'] }),
          { command: 'npm.cmd run mock', args: [], options: { shell: true } },
          JSON.stringify(env),
        )
      }
    })

    it('quotes an argument with a space there', () => {
      assert.equal(
        npmSpawn({ platform: 'win32', env: {}, execPath: WIN_NODE, args: ['run', 'dev', '--', '--base', 'a b/'] }).command,
        'npm.cmd run dev -- --base "a b/"',
      )
    })

    it('doubles the backslashes that end a quoted argument, so its closing quote stays a quote', () => {
      // (node.exe's argument parsing reads `\"` as a literal quote: `"C:\a b\"` would swallow the arguments after it)
      assert.equal(
        npmSpawn({ platform: 'win32', env: {}, execPath: WIN_NODE, args: ['run', 'dev', '--', '--base', 'C:\\a b\\', '--x', 'C:\\c\\'] }).command,
        'npm.cmd run dev -- --base "C:\\a b\\\\" --x C:\\c\\',
      )
      // (a run of them doubled whole: three before the quote would read as a literal quote again)
      assert.equal(npmSpawn({ platform: 'win32', env: {}, execPath: WIN_NODE, args: ['a b\\\\'] }).command, 'npm.cmd "a b\\\\\\\\"')
    })

    it('refuses an argument cmd.exe would read as an operator', () => {
      for (const arg of ['a&b', 'a|b', 'a>b', 'a<b', 'a^b', '%PATH%', 'a"b', 'a!b', 'a\nb', 'a\rb']) {
        assert.throws(() => npmSpawn({ platform: 'win32', env: {}, execPath: WIN_NODE, args: ['run', 'dev', '--', arg] }),
          /cannot be passed through cmd\.exe/, arg)
      }
    })

    it('starts npm with no shell elsewhere, its arguments as they are', () => {
      for (const platform of ['linux', 'darwin']) {
        assert.deepEqual(
          npmSpawn({ platform, env: {}, execPath: NODE, args: ['run', 'dev', '--', 'a&b'] }),
          { command: 'npm', args: ['run', 'dev', '--', 'a&b'], options: { shell: false } },
          platform,
        )
      }
    })

    it("does not run another package manager's CLI with node", () => {
      for (const tool of ['/home/u/.bun/bin/bun', '/usr/lib/node_modules/pnpm/bin/pnpm.cjs', '/x/yarn/bin/yarn.js']) {
        assert.deepEqual(
          npmSpawn({ platform: 'linux', env: { npm_execpath: tool }, execPath: NODE, args: ['run', 'mock'] }),
          { command: 'npm', args: ['run', 'mock'], options: { shell: false } },
          tool,
        )
      }
    })
  })

  it('returns a copy of the arguments it is given, never the same array', () => {
    const args = ['run', 'dev', '--', '--host']
    for (const input of [{ platform: 'win32', env: { npm_execpath: WIN_NPM_CLI }, execPath: WIN_NODE, args },
      { platform: 'linux', env: {}, execPath: NODE, args }]) {
      const result = npmSpawn(input)
      assert.notStrictEqual(result.args, args)
      assert.deepEqual(args, ['run', 'dev', '--', '--host'])
    }
  })
})

describe('exitTracker', () => {
  it('keeps the first exit code: a clean exit stays clean when the other side is stopped after it', () => {
    const exits = exitTracker()
    assert.equal(exits.settle(0), 0)
    assert.equal(exits.settle(1), 0)
  })

  it('keeps a real failure when the side stopped after it ends by a signal (POSIX) or with code 1 (taskkill /F)', () => {
    const exits = exitTracker()
    assert.equal(exits.settle(2), 2)
    assert.equal(exits.settle(0), 2)
  })

  it('ignores the exit of a child this script stopped, whatever its code', () => {
    const exits = exitTracker()
    const stoppedChild = {}
    exits.markStopped(stoppedChild)
    assert.deepEqual(exits.exitOf(stoppedChild, 1, null), { ours: true, failed: false })
  })

  it('reports a child that ended on its own with a non-zero code, and not one ended by a signal or with 0', () => {
    const exits = exitTracker()
    assert.deepEqual(exits.exitOf({}, 1, null), { ours: false, failed: true })
    assert.deepEqual(exits.exitOf({}, null, 'SIGTERM'), { ours: false, failed: false })
    assert.deepEqual(exits.exitOf({}, 0, null), { ours: false, failed: false })
  })
})

describe('treeStop', () => {
  it('ends the whole tree with taskkill /T /F on Windows, where kill() would leave the grandchild running', () => {
    assert.deepEqual(treeStop({ platform: 'win32', pid: 4242 }), { command: 'taskkill', args: ['/pid', '4242', '/T', '/F'] })
  })

  it('leaves it to child.kill elsewhere, where npm forwards the signal to the script it runs', () => {
    for (const platform of ['linux', 'darwin']) assert.equal(treeStop({ platform, pid: 4242 }), null, platform)
  })

  it('names no process when the child never got a pid (it failed to start)', () => {
    for (const pid of [undefined, 0, -1, 1.5]) assert.equal(treeStop({ platform: 'win32', pid }), null, String(pid))
  })
})
