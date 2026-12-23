/**
 * The `save_brand_settings` fields, shared with the SPA's approval boundary
 * (`frontend/src/assistant/approvals/schemas.ts` imports this module through `@stream`); each side adds
 * its own "at least one field" message. Pure on purpose: zod only, because the SPA bundles it.
 */
import { z } from 'zod';
import { nonEmpty } from './text-schemas.js';

export const MAX_BRAND_LIST_ITEMS = 50;

const brandList = (itemMax: number) => z.array(z.string().trim().min(1).max(itemMax)).max(MAX_BRAND_LIST_ITEMS);

/** The brand settings a write may change, each optional. */
export const brandSettingsShape = {
  brand_name: nonEmpty(200).optional(),
  brand_handles: brandList(100).optional(),
  hashtags: brandList(100).optional(),
  urls_to_track: brandList(200).optional(),
};
