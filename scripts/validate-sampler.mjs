#!/usr/bin/env node
/**
 * The opt-in sampler of a full validate (VALIDATE_SAMPLE=1): every few seconds, one row of what the machine had left
 * while the suites ran, so a vitest worker that dies as it starts (a SIGSEGV, beside a slow teardown) can be matched
 * to the memory, the swap and the number of live workers at that moment.
 *
 *   node scripts/validate-sampler.mjs <out.tsv> [interval seconds, 0.01 to 3600, default 5] --parent <pid>
 *   (--parent: the run it samples; validate.sh passes its own pid)
 *
 * - Read-only: it reads /proc/meminfo, /proc/loadavg and each process's cmdline (VALIDATE_SAMPLER_PROC points it at
 *   another folder: the tests' fake /proc); it changes nothing and starts nothing but, where there is no /proc
 *   (macOS), one `ps -o stat=` a row to tell whether its --parent is a zombie.
 * - Rows: `time  mem_available_mb  swap_used_mb  vitest_workers  load1` (tab-separated, the header first). A worker is
 *   a node process running vitest's dist/workers/forks.js, on the whole machine (other runs' workers count too).
 *   A row is context for a crash's time, not the crash itself: a worker dies within milliseconds of starting, and the
 *   kernel's segfault line is what names where.
 * - Bounded: it stops on SIGTERM or SIGINT, when the --parent is gone (a zombie, exited but not yet reaped, counts as
 *   gone), when it is handed to another parent (its starter exited), and after 6 hours at most.
 * validate.sh starts it only when VALIDATE_SAMPLE=1 and stops it before its report.
 * scripts/validate-sampler.test.mjs tests it.
 */
import { spawnSync } from 'node:child_process';
import { appendFileSync, existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

export const HEADER = 'time\tmem_available_mb\tswap_used_mb\tvitest_workers\tload1';
const WORKER = /\/vitest\/dist\/workers\/forks\.js$/;
const MAX_MS = 6 * 3600 * 1000;

/** MemAvailable, and SwapTotal minus SwapFree, in MB (null when the kernel gives no MemAvailable). */
export function parseMeminfo(text) {
  const kb = (key) => {
    const line = text.match(new RegExp(`^${key}:\\s+(\\d+) kB$`, 'm'));
    return line ? Number(line[1]) : null;
  };
  const available = kb('MemAvailable');
  return {
    availableMb: available === null ? null : Math.round(available / 1024),
    swapUsedMb: Math.round(((kb('SwapTotal') ?? 0) - (kb('SwapFree') ?? 0)) / 1024),
  };
}

/** How many of these argv lists are vitest forks workers: a node binary running vitest's forks.js (after any node
 *  options, such as an execArgv vitest passes). On the whole machine: other runs' workers count too. */
export function countVitestWorkers(argvs) {
  return argvs.filter((argv) => /(^|\/)node$/.test(argv[0] ?? '') && argv.slice(1).some((arg) => WORKER.test(arg))).length;
}

/** Every process's argv under `proc` (a process gone while it is read is skipped). */
function processArgvs(proc) {
  const out = [];
  for (const name of readdirSync(proc)) {
    if (!/^\d+$/.test(name)) continue;
    try {
      out.push(readFileSync(join(proc, name, 'cmdline'), 'utf8').split('\0').filter(Boolean));
    } catch {
      // the process ended between the listing and the read
    }
  }
  return out;
}

/** One row from `proc` at `now`. */
export function sample(proc, now = new Date()) {
  const { availableMb, swapUsedMb } = parseMeminfo(readFileSync(join(proc, 'meminfo'), 'utf8'));
  const load1 = readFileSync(join(proc, 'loadavg'), 'utf8').split(/\s+/)[0];
  const time = now.toISOString().replace(/\.\d{3}Z$/, 'Z');
  return [time, availableMb ?? '', swapUsedMb, countVitestWorkers(processArgvs(proc)), load1].join('\t');
}

/** The one-letter state of `pid` ('Z' a zombie), or '' when it cannot be read. From the real /proc (whatever
 *  VALIDATE_SAMPLER_PROC says): /proc/<pid>/stat is "pid (comm) state ...", the state the first field after the last
 *  ')'. Where there is no /proc (macOS), from `ps -o stat= -p <pid>` (POSIX; its first letter is the same state). */
function processState(pid) {
  try {
    const stat = readFileSync(`/proc/${pid}/stat`, 'utf8');
    return stat.slice(stat.lastIndexOf(')') + 2, stat.lastIndexOf(')') + 3);
  } catch {
    // no /proc entry: another system, or the process is gone
  }
  if (existsSync('/proc/self/stat')) return '';   // a /proc without the pid: nothing for ps to add
  const ps = spawnSync('ps', ['-o', 'stat=', '-p', String(pid)], { encoding: 'utf8', timeout: 5000 });
  return ps.status === 0 ? (ps.stdout ?? '').trim().charAt(0) : '';
}

/** Whether `pid` still runs: it exists and is not a zombie (an exited process its parent has not reaped yet, which a
 *  signal 0 still reaches). A state that cannot be read leaves the signal's answer standing. */
function alive(pid) {
  try {
    process.kill(pid, 0);
  } catch (error) {
    if (error.code !== 'EPERM') return false;
  }
  return processState(pid) !== 'Z';
}

/** The script: header, then a row every interval until it is stopped, its parent is gone, or MAX_MS has passed. */
export function main(argv, proc = process.env.VALIDATE_SAMPLER_PROC || '/proc') {
  const parentAt = argv.indexOf('--parent');
  const parent = parentAt === -1 ? null : Number(argv[parentAt + 1]);
  const [out, seconds = '5'] = parentAt === -1 ? argv : argv.slice(0, parentAt);
  const interval = Number(seconds) * 1000;
  // --parent is required: the run it samples, named by its pid, so its end is known whatever reparenting does (a
  // starter gone before this reads its own parent leaves no way to tell).
  if (!out || !(interval >= 10 && interval <= 3600 * 1000) || !(Number.isInteger(parent) && parent > 1)) {
    process.stderr.write('usage: node scripts/validate-sampler.mjs <out.tsv> [interval seconds, 0.01 to 3600] --parent <pid>\n');
    return Promise.resolve(2);
  }
  const startedBy = process.ppid;   // read before the header: a test waits for the header to know it is read
  writeFileSync(out, `${HEADER}\n`);
  const started = Date.now();
  return new Promise((resolve) => {
    const stop = () => { clearInterval(timer); resolve(0); };
    const tick = () => {
      // The run gone: --parent no longer running (a zombie counts as gone), or this handed to another parent.
      if (!alive(parent) || process.ppid !== startedBy || Date.now() - started > MAX_MS) return stop();
      try {
        appendFileSync(out, `${sample(proc)}\n`);
      } catch (error) {
        process.stderr.write(`validate-sampler: ${error.message}\n`);
      }
      return undefined;
    };
    const timer = setInterval(tick, interval);
    process.once('SIGTERM', stop);
    process.once('SIGINT', stop);
    tick();
  });
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  process.exitCode = await main(process.argv.slice(2));
}
