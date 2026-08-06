import { z } from 'zod';
import dotenv from 'dotenv';

dotenv.config();

/**
 * Config is validated lazily and per-section: `hixfield make --dry-run` must work
 * with only Higgsfield credentials present, so we never demand Instagram or
 * storage secrets until the step that actually needs them runs.
 */

/**
 * Every field carries an explicit message naming its environment variable —
 * zod's default "Required" tells someone staring at a failed run nothing about
 * which variable to go and set.
 */
const required = (envVar: string) =>
  z.string({ required_error: `${envVar} is not set`, invalid_type_error: `${envVar} is not set` })
    .min(1, `${envVar} is empty`);

const higgsfieldSchema = z.object({
  credentials: required('HF_CREDENTIALS').regex(
    /^[^:]+:[^:]+$/,
    'HF_CREDENTIALS must look like "KEY_ID:KEY_SECRET"',
  ),
});

const instagramSchema = z.object({
  igUserId: required('IG_USER_ID'),
  accessToken: required('IG_ACCESS_TOKEN'),
  graphVersion: z.string().default('v21.0'),
});

const storageSchema = z.object({
  bucket: required('STORAGE_BUCKET'),
  region: z.string().default('auto'),
  endpoint: z.string().url('STORAGE_ENDPOINT must be a full URL').optional(),
  accessKeyId: required('STORAGE_ACCESS_KEY_ID'),
  secretAccessKey: required('STORAGE_SECRET_ACCESS_KEY'),
  publicBaseUrl: required('STORAGE_PUBLIC_BASE_URL').url(
    'STORAGE_PUBLIC_BASE_URL must be a full URL, e.g. https://cdn.example.com',
  ),
});

export type HiggsfieldConfig = z.infer<typeof higgsfieldSchema>;
export type InstagramConfig = z.infer<typeof instagramSchema>;
export type StorageConfig = z.infer<typeof storageSchema>;

export class ConfigError extends Error {
  readonly issues: string[];

  constructor(section: string, issues: z.ZodIssue[]) {
    const messages = issues.map((i) => i.message);
    super(
      `Missing or invalid ${section} configuration:\n` +
        `${messages.map((m) => `  - ${m}`).join('\n')}\n\nSee .env.example.`,
    );
    this.name = 'ConfigError';
    this.issues = messages;
  }
}

function parse<S extends z.ZodTypeAny>(section: string, schema: S, raw: unknown): z.infer<S> {
  const result = schema.safeParse(raw);
  if (!result.success) throw new ConfigError(section, result.error.issues);
  return result.data;
}

export function higgsfieldConfig(): HiggsfieldConfig {
  const credentials =
    process.env.HF_CREDENTIALS ??
    (process.env.HF_API_KEY && process.env.HF_API_SECRET
      ? `${process.env.HF_API_KEY}:${process.env.HF_API_SECRET}`
      : undefined);
  return parse('Higgsfield', higgsfieldSchema, { credentials });
}

export function instagramConfig(): InstagramConfig {
  return parse('Instagram', instagramSchema, {
    igUserId: process.env.IG_USER_ID,
    accessToken: process.env.IG_ACCESS_TOKEN,
    graphVersion: process.env.IG_GRAPH_VERSION || undefined,
  });
}

export function storageConfig(): StorageConfig {
  return parse('storage', storageSchema, {
    bucket: process.env.STORAGE_BUCKET,
    region: process.env.STORAGE_REGION || undefined,
    endpoint: process.env.STORAGE_ENDPOINT || undefined,
    accessKeyId: process.env.STORAGE_ACCESS_KEY_ID,
    secretAccessKey: process.env.STORAGE_SECRET_ACCESS_KEY,
    publicBaseUrl: process.env.STORAGE_PUBLIC_BASE_URL,
  });
}

/** Reports which sections are configured without throwing — used by `doctor`. */
export function configStatus() {
  const check = (fn: () => unknown) => {
    try {
      fn();
      return { ok: true as const, issues: [] as string[] };
    } catch (err) {
      const issues = err instanceof ConfigError ? err.issues : [(err as Error).message];
      return { ok: false as const, issues };
    }
  };
  return {
    higgsfield: check(higgsfieldConfig),
    instagram: check(instagramConfig),
    storage: check(storageConfig),
  };
}
