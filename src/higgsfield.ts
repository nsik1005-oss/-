import { HiggsfieldClient, SoulIdStatus } from '@higgsfield/client';
import { higgsfield as hf, config as configureV2 } from '@higgsfield/client/v2';
import type { V2Response } from '@higgsfield/client/v2';
import type { Motion } from '@higgsfield/client';
import { higgsfieldConfig } from './config.ts';
import type { CastMember } from './cast.ts';
import type { Shot } from './concept.ts';
import { logger } from './logger.ts';

/** 9:16 — the only framing Instagram will surface in the Reels tab. */
const PORTRAIT_9x16 = '1152x2048';

let v1: HiggsfieldClient | null = null;
let v2Ready = false;

function credentials(): { apiKey: string; apiSecret: string } {
  const [apiKey, apiSecret] = higgsfieldConfig().credentials.split(':');
  return { apiKey: apiKey!, apiSecret: apiSecret! };
}

/** v1 client: uploads, Soul ID training, motion catalogue. */
export function v1Client(): HiggsfieldClient {
  if (!v1) v1 = new HiggsfieldClient(credentials());
  return v1;
}

/** v2 client: the generation endpoints, which return typed image/video URLs. */
function v2Client() {
  if (!v2Ready) {
    configureV2({ credentials: higgsfieldConfig().credentials });
    v2Ready = true;
  }
  return hf;
}

export function closeClients(): void {
  v1?.close();
  v1 = null;
}

class GenerationError extends Error {
  constructor(what: string, response: V2Response) {
    const hint =
      response.status === 'nsfw'
        ? ' The prompt tripped the safety filter — rewrite the shot prompt.'
        : '';
    super(`${what} finished with status "${response.status}" (request ${response.request_id}).${hint}`);
    this.name = 'GenerationError';
  }
}

export async function uploadLocalImage(buffer: Buffer, format: 'jpeg' | 'png' | 'webp'): Promise<string> {
  return v1Client().uploadImage(buffer, format);
}

export async function trainSoulId(
  name: string,
  imageUrls: string[],
): Promise<{ id: string; status: SoulIdStatus }> {
  if (imageUrls.length < 20) {
    logger.warn(
      `Training "${name}" on ${imageUrls.length} photos. Higgsfield recommends 20+ varied shots ` +
        `(angles, expressions, one full-body) for a Soul ID that truly holds.`,
    );
  }
  const soul = await v1Client().createSoulId(
    {
      name,
      input_images: imageUrls.map((url) => ({ type: 'image_url' as never, image_url: url })),
    },
    true,
  );
  if (!soul.isCompleted) {
    throw new Error(`Soul ID training for "${name}" ended with status "${soul.status}".`);
  }
  return { id: soul.id, status: soul.status };
}

export async function listMotions(): Promise<Motion[]> {
  return v1Client().getMotions();
}

/**
 * Builds the keyframe still for a shot. Character identity is applied here, at
 * the image stage, because the video pass inherits whatever face the still has —
 * pinning it once up front is far more reliable than fighting drift in motion.
 */
export async function generateKeyframe(
  shot: Shot,
  cast: CastMember[],
  lookbook: string,
): Promise<string> {
  const lead = cast[0];
  const promptParts = [shot.keyframe];
  for (const member of cast) promptParts.push(member.appearance);
  if (lookbook) promptParts.push(lookbook);
  const prompt = promptParts.filter(Boolean).join('. ');

  if (cast.length > 1) {
    logger.warn(
      `Shot "${shot.id}" has ${cast.length} cast members, but Soul accepts one identity reference per ` +
        `generation. Locking "${lead!.name}" and steering the others by prompt.`,
    );
  }

  const input: Record<string, unknown> = {
    prompt,
    width_and_height: PORTRAIT_9x16,
    quality: '1080p',
    batch_size: 1,
    enhance_prompt: true,
  };
  if (shot.seed !== undefined) input.seed = shot.seed;

  if (lead?.soulId) {
    input.custom_reference_id = lead.soulId;
    input.custom_reference_strength = lead.referenceStrength;
  } else if (lead?.referenceImageUrl) {
    input.image_reference = { type: 'image_url', image_url: lead.referenceImageUrl };
  }

  const response = await v2Client().subscribe('/v1/text2image/soul', { input, withPolling: true });
  const url = response.images?.[0]?.url;
  if (response.status !== 'completed' || !url) {
    throw new GenerationError(`Keyframe for shot "${shot.id}"`, response);
  }
  return url;
}

/** Animates a keyframe into a clip. Camera language belongs in `shot.motion`. */
export async function generateClip(
  shot: Shot,
  keyframeUrl: string,
  motionId?: string,
): Promise<string> {
  const input: Record<string, unknown> = {
    model: shot.model,
    prompt: shot.motion,
    input_images: [{ type: 'image_url', image_url: keyframeUrl }],
    enhance_prompt: true,
  };
  if (shot.seed !== undefined) input.seed = shot.seed;
  if (motionId) input.motions = [{ id: motionId, strength: shot.motionStrength }];

  const response = await v2Client().subscribe('/v1/image2video/dop', { input, withPolling: true });
  const url = response.video?.url;
  if (response.status !== 'completed' || !url) {
    throw new GenerationError(`Clip for shot "${shot.id}"`, response);
  }
  return url;
}

/**
 * Motion presets are named in concept YAML but the API wants UUIDs, so the
 * catalogue is fetched once per run and matched case-insensitively by name.
 */
export async function motionResolver(): Promise<(name?: string) => string | undefined> {
  let catalogue: Motion[] = [];
  try {
    catalogue = await listMotions();
  } catch (err) {
    logger.warn(`Could not load the motion catalogue (${(err as Error).message}). Presets will be skipped.`);
  }
  const warned = new Set<string>();
  return (name?: string) => {
    if (!name) return undefined;
    const hit = catalogue.find((m) => m.name.toLowerCase() === name.toLowerCase());
    if (!hit && !warned.has(name)) {
      warned.add(name);
      logger.warn(`Unknown motion preset "${name}" — generating without it. See \`hixfield motions\`.`);
    }
    return hit?.id;
  };
}
