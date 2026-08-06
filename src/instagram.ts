import { instagramConfig } from './config.ts';
import { logger } from './logger.ts';

/**
 * Reels publishing is a three-step handshake, not a single upload:
 *   1. POST /{ig-user-id}/media          -> creates a container, returns its id
 *   2. GET  /{container-id}?status_code  -> poll until FINISHED (transcoding)
 *   3. POST /{ig-user-id}/media_publish  -> makes it live
 *
 * Skipping the poll and publishing straight away is the most common cause of
 * "media not ready" errors, so the wait in here is mandatory, not defensive.
 */

const POLL_INTERVAL_MS = 10_000;
const MAX_POLL_MS = 5 * 60_000;

export class InstagramError extends Error {
  constructor(action: string, body: unknown) {
    const err = (body as { error?: { message?: string; code?: number; error_subcode?: number } })?.error;
    const detail = err
      ? `${err.message ?? 'unknown error'} (code ${err.code ?? '?'}${err.error_subcode ? `/${err.error_subcode}` : ''})`
      : JSON.stringify(body);
    super(`Instagram ${action} failed: ${detail}`);
    this.name = 'InstagramError';
  }
}

function graphUrl(pathSegment: string): string {
  const { graphVersion } = instagramConfig();
  return `https://graph.facebook.com/${graphVersion}/${pathSegment}`;
}

async function graphRequest<T>(
  action: string,
  pathSegment: string,
  method: 'GET' | 'POST',
  params: Record<string, string>,
): Promise<T> {
  const { accessToken } = instagramConfig();
  const search = new URLSearchParams({ ...params, access_token: accessToken });
  const url = graphUrl(pathSegment);

  const res = await fetch(method === 'GET' ? `${url}?${search}` : url, {
    method,
    ...(method === 'POST'
      ? {
          headers: { 'content-type': 'application/x-www-form-urlencoded' },
          body: search,
        }
      : {}),
  });

  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new InstagramError(action, body);
  return body as T;
}

export interface PublishOptions {
  videoUrl: string;
  caption: string;
  /** Also place the Reel on the main profile grid. */
  shareToFeed?: boolean;
  /** Public URL of a custom thumbnail. Instagram picks a frame if omitted. */
  coverUrl?: string;
}

export async function createReelContainer(options: PublishOptions): Promise<string> {
  const { igUserId } = instagramConfig();
  const params: Record<string, string> = {
    media_type: 'REELS',
    video_url: options.videoUrl,
    caption: options.caption,
    share_to_feed: String(options.shareToFeed ?? true),
  };
  if (options.coverUrl) params.cover_url = options.coverUrl;

  const body = await graphRequest<{ id: string }>('container creation', `${igUserId}/media`, 'POST', params);
  logger.detail(`container ${body.id} created`);
  return body.id;
}

type ContainerStatus = 'IN_PROGRESS' | 'FINISHED' | 'PUBLISHED' | 'EXPIRED' | 'ERROR';

export async function waitForContainer(containerId: string): Promise<void> {
  const startedAt = Date.now();
  let lastStatus = '';

  while (Date.now() - startedAt < MAX_POLL_MS) {
    const body = await graphRequest<{ status_code: ContainerStatus; status?: string }>(
      'container status check',
      containerId,
      'GET',
      { fields: 'status_code,status' },
    );

    if (body.status_code !== lastStatus) {
      lastStatus = body.status_code;
      logger.detail(`container status: ${body.status_code}`);
    }

    if (body.status_code === 'FINISHED') return;
    if (body.status_code === 'ERROR' || body.status_code === 'EXPIRED') {
      throw new Error(
        `Instagram rejected the video (status ${body.status_code}${body.status ? `: ${body.status}` : ''}). ` +
          `Most often this is a codec or aspect-ratio mismatch — the file must be H.264 MP4.`,
      );
    }
    await new Promise((r) => setTimeout(r, POLL_INTERVAL_MS));
  }
  throw new Error(
    `Instagram was still transcoding after ${MAX_POLL_MS / 60_000} minutes. ` +
      `The container id is ${containerId} if you want to publish it manually later.`,
  );
}

export async function publishContainer(containerId: string): Promise<string> {
  const { igUserId } = instagramConfig();
  const body = await graphRequest<{ id: string }>(
    'publish',
    `${igUserId}/media_publish`,
    'POST',
    { creation_id: containerId },
  );
  return body.id;
}

/**
 * Instagram caps API publishing at 100 posts per rolling 24h. Checking first
 * turns a wasted generation run into an early, clear stop.
 */
export async function checkPublishingQuota(): Promise<{ used: number; cap: number }> {
  const { igUserId } = instagramConfig();
  const body = await graphRequest<{ data?: { quota_usage?: number; config?: { quota_total?: number } }[] }>(
    'quota check',
    `${igUserId}/content_publishing_limit`,
    'GET',
    { fields: 'config,quota_usage' },
  );
  const entry = body.data?.[0];
  const used = entry?.quota_usage ?? 0;
  const cap = entry?.config?.quota_total ?? 100;
  if (used >= cap) {
    throw new Error(`Instagram publishing quota exhausted (${used}/${cap} in the last 24h). Try again later.`);
  }
  return { used, cap };
}

export function permalinkFor(mediaId: string): string {
  return `https://www.instagram.com/p/${mediaId}`;
}
