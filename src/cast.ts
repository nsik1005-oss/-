import { readFile, writeFile, readdir, mkdir } from 'node:fs/promises';
import path from 'node:path';
import { z } from 'zod';
import { logger } from './logger.ts';

export const CAST_DIR = path.resolve('cast');
const CAST_FILE = path.join(CAST_DIR, 'cast.json');

/**
 * The cast registry is what makes the same two people show up in every video.
 *
 * Two levels of identity locking, in order of strength:
 *  - `soulId`: a trained Higgsfield Soul ID. Holds the face across any scene,
 *    style or angle. Needs ~20 varied photos to train. This is the real answer.
 *  - `referenceImageUrl`: a single reference still passed per-generation. Works
 *    immediately with one photo, but drifts more across wildly different scenes.
 *
 * A character may carry both; the generator prefers the Soul ID when present.
 */
const memberSchema = z.object({
  key: z.string().min(1),
  name: z.string().min(1),
  soulId: z.string().optional(),
  referenceImageUrl: z.string().url().optional(),
  /** Baked into every keyframe prompt so wardrobe and vibe stay put too. */
  appearance: z.string().default(''),
  referenceStrength: z.number().min(0).max(1).default(0.9),
});

const registrySchema = z.object({
  members: z.array(memberSchema).default([]),
});

export type CastMember = z.infer<typeof memberSchema>;

export async function loadCast(): Promise<CastMember[]> {
  let raw: string;
  try {
    raw = await readFile(CAST_FILE, 'utf8');
  } catch {
    return [];
  }
  const parsed = registrySchema.safeParse(JSON.parse(raw));
  if (!parsed.success) {
    throw new Error(`cast/cast.json is malformed: ${parsed.error.issues[0]?.message ?? 'unknown error'}`);
  }
  return parsed.data.members;
}

export async function saveCast(members: CastMember[]): Promise<void> {
  await mkdir(CAST_DIR, { recursive: true });
  await writeFile(CAST_FILE, `${JSON.stringify({ members }, null, 2)}\n`, 'utf8');
}

export async function upsertMember(member: CastMember): Promise<void> {
  const members = await loadCast();
  const i = members.findIndex((m) => m.key === member.key);
  if (i >= 0) members[i] = member;
  else members.push(member);
  await saveCast(members);
}

/**
 * Resolves the cast keys a shot asks for. Throws on unknown keys rather than
 * silently generating a stranger — a wrong face is the one failure mode this
 * whole pipeline exists to prevent.
 */
export function resolveShotCast(keys: string[], roster: CastMember[]): CastMember[] {
  return keys.map((key) => {
    const found = roster.find((m) => m.key === key);
    if (!found) {
      const known = roster.map((m) => m.key).join(', ') || '(none registered)';
      throw new Error(`Unknown cast member "${key}". Registered: ${known}. Add one with \`hixfield cast add\`.`);
    }
    if (!found.soulId && !found.referenceImageUrl) {
      throw new Error(
        `Cast member "${key}" has neither a soulId nor a referenceImageUrl, so their face cannot be pinned. ` +
          `Re-run \`hixfield cast add ${key}\`.`,
      );
    }
    return found;
  });
}

/** Warn once per run when a character is riding on the weaker consistency path. */
export function warnOnWeakConsistency(members: CastMember[]): void {
  for (const m of members) {
    if (!m.soulId && m.referenceImageUrl) {
      logger.warn(
        `"${m.name}" is using a single reference image, not a trained Soul ID. ` +
          `Expect some drift across very different scenes — train a Soul ID for locked consistency.`,
      );
    }
  }
}

const IMAGE_EXT = /\.(jpe?g|png|webp)$/i;

export async function readPhotoDir(dir: string): Promise<{ file: string; buffer: Buffer }[]> {
  const abs = path.resolve(dir);
  let entries: string[];
  try {
    entries = await readdir(abs);
  } catch {
    throw new Error(`Photo directory not found: ${abs}`);
  }
  const files = entries.filter((f) => IMAGE_EXT.test(f)).sort();
  if (files.length === 0) throw new Error(`No .jpg/.png/.webp images found in ${abs}`);
  return Promise.all(
    files.map(async (file) => ({ file, buffer: await readFile(path.join(abs, file)) })),
  );
}

export function imageFormat(file: string): 'jpeg' | 'png' | 'webp' {
  const ext = path.extname(file).toLowerCase();
  if (ext === '.png') return 'png';
  if (ext === '.webp') return 'webp';
  return 'jpeg';
}
