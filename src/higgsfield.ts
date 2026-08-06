import { HiggsfieldClient } from '@higgsfield/client';
import { higgsfield as hf, config as configureV2 } from '@higgsfield/client/v2';
import type { V2Response } from '@higgsfield/client/v2';
import type { Motion } from '@higgsfield/client';
import { higgsfieldConfig } from './config.ts';
import type { Shot } from './concept.ts';
import { logger } from './logger.ts';

/** 9:16 — the framing Instagram surfaces in the Reels tab. */
const PORTRAIT_9x16 = '1152x2048';

let v1: HiggsfieldClient | null = null;
let v2Ready = false;

function credentials(): { apiKey: string; apiSecret: string } {
  const [apiKey, apiSecret] = higgsfieldConfig().credentials.split(':');
  return { apiKey: apiKey!, apiSecret: apiSecret! };
}

/** v1 client: the motion catalogue. */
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
      response.status === 'nsfw' ? ' The prompt tripped the safety filter — rewrite the shot prompt.' : '';
    super(`${what} finished with status "${response.status}" (request ${response.request_id}).${hint}`);
    this.name = 'GenerationError';
  }
}

export async function listMotions(): Promise<Motion[]> {
  return v1Client().getMotions();
}

/**
 * Builds the keyframe still for a shot. Everything about how the frame looks —
 * subject, wardrobe, lighting, lens — is decided here, because the video pass
 * inherits the still and can only add movement to it.
 */
export async function generateKeyframe(shot: Shot, lookbook: string): Promise<string> {
  const prompt = [shot.keyframe, lookbook].filter(Boolean).join('. ');

  const input: Record<string, unknown> = {
    prompt,
    width_and_height: PORTRAIT_9x16,
    quality: '1080p',
    batch_size: 1,
    enhance_prompt: true,
  };
  if (shot.seed !== undefined) input.seed = shot.seed;

  const response = await v2Client().subscribe('/v1/text2image/soul', { input, withPolling: true });
  const url = response.images?.[0]?.url;
  if (response.status !== 'completed' || !url) {
    throw new GenerationError(`Keyframe for shot "${shot.id}"`, response);
  }
  return url;
}

/** Animates a keyframe into a clip. Camera language belongs in `shot.motion`. */
export async function generateClip(shot: Shot, keyframeUrl: string, motionId?: string): Promise<string> {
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
      logger.warn(`Unknown motion preset "${name}" — generating without it. See \`npm run motions\`.`);
    }
    return hit?.id;
  };
}
