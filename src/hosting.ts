import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { S3Client, PutObjectCommand } from '@aws-sdk/client-s3';
import { storageConfig } from './config.ts';
import { logger } from './logger.ts';

/**
 * Instagram fetches the video from a URL server-side, so the finished cut has to
 * live somewhere publicly reachable before publishing. Higgsfield's own result
 * URLs are short-lived and not a safe source for that fetch, hence this step.
 *
 * Anything S3-compatible works — Cloudflare R2, Backblaze B2, AWS S3 — by
 * pointing STORAGE_ENDPOINT at the provider.
 */
export async function publishToPublicUrl(file: string, keyPrefix: string): Promise<string> {
  const cfg = storageConfig();
  const client = new S3Client({
    region: cfg.region,
    ...(cfg.endpoint ? { endpoint: cfg.endpoint } : {}),
    credentials: {
      accessKeyId: cfg.accessKeyId,
      secretAccessKey: cfg.secretAccessKey,
    },
  });

  const key = `${keyPrefix}/${path.basename(file)}`.replace(/^\/+/, '');
  const body = await readFile(file);

  await client.send(
    new PutObjectCommand({
      Bucket: cfg.bucket,
      Key: key,
      Body: body,
      ContentType: 'video/mp4',
    }),
  );
  client.destroy();

  const url = `${cfg.publicBaseUrl.replace(/\/+$/, '')}/${key}`;
  logger.detail(`hosted at ${url}`);
  return url;
}

/**
 * Confirms the object is actually anonymously readable. Worth the extra request:
 * a private bucket produces a confusing Instagram-side error much later, long
 * after the expensive generation work is already paid for.
 */
export async function verifyPubliclyReachable(url: string): Promise<void> {
  let res: Response;
  try {
    res = await fetch(url, { method: 'HEAD' });
  } catch (err) {
    throw new Error(`Hosted video is unreachable at ${url}: ${(err as Error).message}`);
  }
  if (!res.ok) {
    throw new Error(
      `Hosted video is not publicly readable (${res.status} ${res.statusText}) at ${url}. ` +
        `Instagram fetches this URL server-side, so the object must allow anonymous reads.`,
    );
  }
}
