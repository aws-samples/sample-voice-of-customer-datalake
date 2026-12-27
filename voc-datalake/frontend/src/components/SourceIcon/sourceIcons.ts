/**
 * @fileoverview The one place a feedback source becomes an icon.
 *
 * Feedback items carry a `source_platform` (and sometimes a `source_channel`);
 * plugin manifests carry a plain `icon` word. Both resolve to a lucide glyph
 * here (the same icon set as the navigation), so no source is ever shown as an
 * emoji. A plugin's own source takes its manifest's icon (never its id spelled
 * here, TENETS.md tenet 5); any other source needs one line in one map.
 *
 * @module components/SourceIcon/sourceIcons
 */
import {
  CircleDot, FlaskConical, Globe, MessageSquare, MessageSquareText, Package, PenLine, Plug, Smartphone,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { bundledPlugin } from '../../plugins/capabilities'

/** Feedback `source_platform` / `source_channel` values that are no plugin's own id → icon. */
const PLATFORM_ICONS: Readonly<Record<string, LucideIcon>> = {
  web_scrape: Globe,
  web_scrape_jsonld: Globe,
  manual_import: PenLine,
  feedback_form: MessageSquareText,
  prototype_feedback: MessageSquareText,
}

/** Plugin manifest `icon` words (plugins/<id>/manifest.json) → icon. */
const MANIFEST_ICONS: Readonly<Record<string, LucideIcon>> = {
  Web: Globe,
  iOS: Smartphone,
  Android: Smartphone,
  // An issue tracker: lucide's brand logos are deprecated, so the "issue" glyph.
  GitHub: CircleDot,
  Package,
  Synthetic: FlaskConical,
  Plugin: Plug,
}

/** `Object.hasOwn`, so an inherited name such as `constructor` never answers. */
function lookup(map: Readonly<Record<string, LucideIcon>>, key: string | undefined): LucideIcon | undefined {
  return key !== undefined && Object.hasOwn(map, key) ? map[key] : undefined
}

/** The icon a plugin's own source id, or a source in {@link PLATFORM_ICONS}, takes; undefined for any other id. */
function knownIcon(id: string | undefined): LucideIcon | undefined {
  const plugin = id === undefined ? undefined : bundledPlugin(id)
  return plugin === undefined ? lookup(PLATFORM_ICONS, id) : manifestIcon(plugin.icon, plugin.category)
}

/** The icon for a feedback item's source; scrapers (`scraper_*`) and web-review sites (`web_*`) are web sources. An
 *  unknown platform falls back to its channel's icon (a plugin's id there too), then to a generic message icon. */
export function sourceIcon(platform: string, channel?: string): LucideIcon {
  const webSource = platform.startsWith('scraper_') || platform.startsWith('web_')
  return knownIcon(platform) ?? (webSource ? Globe : knownIcon(channel)) ?? MessageSquare
}

/** The icon for a plugin manifest; an unknown word falls back by category. */
export function manifestIcon(icon: string, category?: string): LucideIcon {
  return lookup(MANIFEST_ICONS, icon) ?? (category === 'import' ? Package : Plug)
}
