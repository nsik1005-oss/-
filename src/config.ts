import { z } from 'zod';
import dotenv from 'dotenv';

dotenv.config();

/**
 * Every field carries an explicit message naming its environment variable —
 * zod's default "Required" tells someone staring at a failed run nothing about
 * which variable to go and set.
 */
const required = (envVar: string) =>
  z
    .string({ required_error: `${envVar} is not set`, invalid_type_error: `${envVar} is not set` })
    .min(1, `${envVar} is empty`);

const higgsfieldSchema = z.object({
  credentials: required('HF_CREDENTIALS').regex(
    /^[^:]+:[^:]+$/,
    'HF_CREDENTIALS must look like "KEY_ID:KEY_SECRET"',
  ),
});

export type HiggsfieldConfig = z.infer<typeof higgsfieldSchema>;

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

export function higgsfieldConfig(): HiggsfieldConfig {
  const credentials =
    process.env.HF_CREDENTIALS ??
    (process.env.HF_API_KEY && process.env.HF_API_SECRET
      ? `${process.env.HF_API_KEY}:${process.env.HF_API_SECRET}`
      : undefined);

  const result = higgsfieldSchema.safeParse({ credentials });
  if (!result.success) throw new ConfigError('Higgsfield', result.error.issues);
  return result.data;
}

/** Reports configuration state without throwing — used by `doctor`. */
export function configStatus() {
  try {
    higgsfieldConfig();
    return { higgsfield: { ok: true as const, issues: [] as string[] } };
  } catch (err) {
    const issues = err instanceof ConfigError ? err.issues : [(err as Error).message];
    return { higgsfield: { ok: false as const, issues } };
  }
}
