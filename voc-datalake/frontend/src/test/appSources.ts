/**
 * App sources for the source-scanning specs. The design-system residue tests (theme/*.test.ts) read every
 * non-test `.tsx` under src/, minus what docs/kiro-design-system.md puts out of scope (print/PDF renderers,
 * the embeddable form themes, generated prototypes); the whole-app contracts read every non-test `.ts`/`.tsx`.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, resolve } from 'node:path'

const SRC_ROOT = resolve(__dirname, '..')

const OUT_OF_SCOPE = ['PDF', 'printUtils', 'formTemplates', 'PrototypeRenderer']

/** Every file under `dir` (recursively) whose name passes `keep`, as an absolute path. */
function walk(dir: string, keep: (name: string) => boolean): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) return walk(path, keep)
    return keep(name) ? [path] : []
  })
}

const SOURCE_FILE = /\.(ts|tsx)$/

/**
 * Every production `.ts` / `.tsx` path under `dir`: what `spec` matches (the caller's specs, fixtures and test
 * helpers, matched on the whole path) and `.d.ts` files left out. The source scans' walk (importCycles.test.ts,
 * locationParams.test.ts).
 */
export function productionSourcePaths(dir: string, spec: RegExp): string[] {
  return walk(dir, (name) => SOURCE_FILE.test(name) && !name.endsWith('.d.ts')).filter((path) => !spec.test(path))
}

const inAppUiScope = (name: string): boolean =>
  name.endsWith('.tsx') && !name.includes('.test.') && !OUT_OF_SCOPE.some((part) => name.includes(part))

const appUiFiles = (): string[] => walk(SRC_ROOT, inAppUiScope)

/**
 * Every in-scope app `.ts` and `.tsx` file (specs, `src/test/` and the out-of-scope renderers left out), as
 * `{ at: path/from/src, source }`: what the palette residue rule reads (theme/paletteClasses.test.ts).
 */
export function appUiSources(): Array<{ at: string; source: string }> {
  return productionSourcePaths(SRC_ROOT, /\.(test|spec)\.tsx?$|[/\\]test[/\\]/u)
    .filter((path) => !OUT_OF_SCOPE.some((part) => path.slice(SRC_ROOT.length).includes(part)))
    .map((file) => ({ at: relative(SRC_ROOT, file).split('\\').join('/'), source: readFileSync(file, 'utf8') }))
}

/** Every in-scope app `.tsx` file, as `{ at: path/from/src.tsx, source }`. */
export function appTsxFiles(): Array<{ at: string; source: string }> {
  return appUiFiles().map((file) => ({ at: relative(SRC_ROOT, file), source: readFileSync(file, 'utf8') }))
}

/** Every non-test `.ts` / `.tsx` file under src (nothing out of scope), as a path from src. */
export function allSourceFiles(): string[] {
  return walk(SRC_ROOT, (name) => /\.tsx?$/u.test(name) && !/\.(?:test|spec)\.tsx?$/u.test(name))
    .map((path) => relative(SRC_ROOT, path))
}

/** One entry per source line: `at` is `path/from/src.tsx:line`. */
export function appTsxLines(): Array<{ at: string; line: string }> {
  return appUiFiles().flatMap((file) => readFileSync(file, 'utf8').split('\n')
    .map((line, i) => ({ at: `${relative(SRC_ROOT, file)}:${i + 1}`, line })))
}

/** The string literals on a source line (odd segments between quotes/backticks). */
export function stringLiterals(line: string): string[] {
  return line.split(/["'`]/).filter((_, i) => i % 2 === 1)
}

/** A line that is only a comment (`//`, `*`, `/*`, `{/*`). */
export function isCommentLine(line: string): boolean {
  const trimmed = line.trim()
  return ['//', '*', '/*', '{/*'].some((prefix) => trimmed.startsWith(prefix))
}
