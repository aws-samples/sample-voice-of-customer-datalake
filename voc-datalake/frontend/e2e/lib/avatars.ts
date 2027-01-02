/**
 * Which S3 avatar objects belong to a set of personas: the read-only proof that
 * a project delete swept them (s3 step 12).
 *
 * The key layout is `lambda/shared/avatar.py`'s, under the scope's prefix (`avatar_prefix`): `avatars/` for the
 * deployment, `ws/{ws}/avatars/` in a workspace (8.00.00, docs/multi-workspace.md):
 * - current: content-addressed, one new key per image,
 *   `{prefix}{persona_id}/{sha256[:24]}.{ext}` (`avatar_object_key`);
 * - legacy (the deployment's only; a workspace's avatars are all content-addressed): the flat
 *   `avatars/{persona_id}.{ext}` (`avatar_object_keys`, one per historical extension).
 * QA 3.00.00 S4: the proof listed only the flat keys, so on 3.00.00 it found
 * nothing before the delete and could never see a leftover. 8.00.00: it listed only `avatars/`, so in a workspace it
 * again found nothing (and the personas' `ws/…` URLs were not read as avatar keys).
 */
import { execFileSync } from 'node:child_process'

export const AVATAR_PREFIX = 'avatars/'
/** `_HISTORICAL_EXTENSIONS` of shared/avatar.py (legacy flat keys only). */
const LEGACY_EXTENSIONS: readonly string[] = ['jpeg', 'png', 'jpg', 'webp']
/** A workspace's avatar prefix, `ws/{ws}/avatars/` (scoped_keys.py `scoped_object_key`), its id one path segment. */
const WORKSPACE_AVATAR_KEY = /^ws\/[^/]+\/avatars\//

/** Where a scope's avatar objects live: the deployment's (`null`) or the workspace `workspaceId`'s. */
export function avatarPrefix(workspaceId: string | null = null): string {
  return workspaceId === null ? AVATAR_PREFIX : `ws/${workspaceId}/${AVATAR_PREFIX}`
}

/** Is `key` one of `personaId`'s avatar objects, in either layout, in the scope `workspaceId`? */
export function isAvatarKeyOf(key: string, personaId: string, workspaceId: string | null = null): boolean {
  if (personaId === '') return false
  const base = `${avatarPrefix(workspaceId)}${personaId}`
  if (workspaceId === null && LEGACY_EXTENSIONS.some((ext) => key === `${base}.${ext}`)) return true
  // Nested: exactly one segment under the persona's own prefix (`persona_1/` never matches `persona_10/`).
  if (!key.startsWith(`${base}/`)) return false
  const file = key.slice(base.length + 1)
  return file !== '' && !file.includes('/')
}

/** The keys in `keys` that are avatars of `personaIds` in the scope `workspaceId`, sorted. */
export function avatarKeysOf(personaIds: readonly string[], keys: readonly string[], workspaceId: string | null = null): string[] {
  return keys.filter((key) => personaIds.some((id) => isAvatarKeyOf(key, id, workspaceId))).sort()
}

/** The S3 key of a signed CDN avatar URL (`https://cdn/avatars/…` or `https://cdn/ws/{ws}/avatars/…`), else null. */
export function avatarKeyOfUrl(url: string): string | null {
  try {
    const key = decodeURIComponent(new URL(url).pathname.replace(/^\/+/, ''))
    return key.startsWith(AVATAR_PREFIX) || WORKSPACE_AVATAR_KEY.test(key) ? key : null
  } catch {
    return null
  }
}

/** Every key under `prefix` in `bucket` (read-only `aws s3api list-objects-v2`, the CLI pages itself). */
function listKeys(bucket: string, prefix: string): string[] {
  const out = execFileSync('aws', [
    's3api', 'list-objects-v2', '--bucket', bucket, '--prefix', prefix, '--query', 'Contents[].Key', '--output', 'json',
  ], { encoding: 'utf8', timeout: 60_000 })
  const parsed: unknown = JSON.parse(out.trim() === '' ? 'null' : out)
  return Array.isArray(parsed) ? parsed.filter((k): k is string => typeof k === 'string') : []
}

/**
 * The avatar objects of these personas that exist now, in the scope `workspaceId`, in both layouts. One list per
 * persona (prefix `{scope prefix}{id}`, which covers the nested keys and the flat ones); `isAvatarKeyOf` drops a
 * neighbour such as `avatars/{id}0/…`.
 */
export function existingAvatarKeys(bucket: string, personaIds: readonly string[], workspaceId: string | null = null): string[] {
  const ids = [...new Set(personaIds.filter((id) => id !== ''))]
  const prefix = avatarPrefix(workspaceId)
  return avatarKeysOf(ids, ids.flatMap((id) => listKeys(bucket, `${prefix}${id}`)), workspaceId)
}
