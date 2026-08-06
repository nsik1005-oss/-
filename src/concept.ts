import { readFile, readdir } from 'node:fs/promises';
import path from 'node:path';
import YAML from 'yaml';
import { z } from 'zod';

export const CONCEPTS_DIR = path.resolve('concepts');

/** Instagram only surfaces 5-90s videos in the Reels tab; shots are trimmed to hit that. */
export const REEL_MIN_SECONDS = 5;
export const REEL_MAX_SECONDS = 90;

const shotSchema = z.object({
  id: z.string().min(1),
  /** Character keys from cast.json who appear in this shot. Empty = product-only shot. */
  cast: z.array(z.string()).default([]),
  /** Prompt for the Soul still that seeds the clip. This is where look/wardrobe lives. */
  keyframe: z.string().min(1),
  /** Prompt for the DoP image-to-video pass. This is where camera and action live. */
  motion: z.string().min(1),
  /** Named motion preset resolved against `hixfield motions` output. */
  motionPreset: z.string().optional(),
  motionStrength: z.number().min(0).max(1).default(1),
  /** Target clip length in seconds after trimming. */
  duration: z.number().min(1).max(15).default(5),
  model: z.enum(['dop-lite', 'dop-turbo', 'dop-standard']).default('dop-turbo'),
  /** Fixed seed keeps a shot reproducible across re-runs. */
  seed: z.number().int().min(0).max(1_000_000).optional(),
});

const conceptSchema = z
  .object({
    id: z.string().min(1),
    title: z.string().min(1),
    /** Shared style suffix appended to every keyframe prompt, for one coherent look. */
    lookbook: z.string().default(''),
    caption: z.object({
      hook: z.string().min(1),
      body: z.string().default(''),
      cta: z.string().default(''),
    }),
    hashtags: z.array(z.string()).default([]),
    /** Path to a local audio file mixed under the finished cut. */
    music: z.string().optional(),
    musicVolume: z.number().min(0).max(1).default(0.8),
    shots: z.array(shotSchema).min(1, 'a concept needs at least one shot'),
  })
  .superRefine((concept, ctx) => {
    const total = concept.shots.reduce((sum, s) => sum + s.duration, 0);
    if (total < REEL_MIN_SECONDS || total > REEL_MAX_SECONDS) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message:
          `shot durations total ${total}s; Instagram only shows ${REEL_MIN_SECONDS}-${REEL_MAX_SECONDS}s ` +
          `videos in the Reels tab. Adjust shot durations.`,
      });
    }
    const ids = concept.shots.map((s) => s.id);
    const dupes = ids.filter((id, i) => ids.indexOf(id) !== i);
    if (dupes.length > 0) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: `duplicate shot ids: ${[...new Set(dupes)].join(', ')}`,
      });
    }
  });

export type Shot = z.infer<typeof shotSchema>;
export type Concept = z.infer<typeof conceptSchema>;

export async function loadConcept(idOrPath: string): Promise<Concept> {
  const file = idOrPath.endsWith('.yaml') || idOrPath.endsWith('.yml')
    ? path.resolve(idOrPath)
    : await resolveById(idOrPath);

  let raw: string;
  try {
    raw = await readFile(file, 'utf8');
  } catch {
    throw new Error(`Concept not found: ${idOrPath}. Run \`hixfield concepts\` to list available ones.`);
  }

  const parsed = conceptSchema.safeParse(YAML.parse(raw));
  if (!parsed.success) {
    const lines = parsed.error.issues
      .map((i) => `  - ${i.path.join('.') || '(root)'}: ${i.message}`)
      .join('\n');
    throw new Error(`Invalid concept ${path.basename(file)}:\n${lines}`);
  }
  return parsed.data;
}

async function resolveById(id: string): Promise<string> {
  const entries = await readdir(CONCEPTS_DIR).catch(() => [] as string[]);
  const match = entries.find(
    (f) => f === `${id}.yaml` || f === `${id}.yml` || f.replace(/\.ya?ml$/, '').endsWith(`-${id}`),
  );
  if (!match) throw new Error(`Concept not found: ${id}. Run \`hixfield concepts\` to list available ones.`);
  return path.join(CONCEPTS_DIR, match);
}

export async function listConcepts(): Promise<Concept[]> {
  const entries = await readdir(CONCEPTS_DIR).catch(() => [] as string[]);
  const files = entries.filter((f) => /\.ya?ml$/.test(f)).sort();
  const out: Concept[] = [];
  for (const f of files) {
    try {
      out.push(await loadConcept(path.join(CONCEPTS_DIR, f)));
    } catch {
      // A malformed concept shouldn't hide the healthy ones from the listing.
    }
  }
  return out;
}

export function totalDuration(concept: Concept): number {
  return concept.shots.reduce((sum, s) => sum + s.duration, 0);
}
